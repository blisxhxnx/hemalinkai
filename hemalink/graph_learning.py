"""Module 3 - temporal heterogeneous patient-donor graph link prediction.

Task: predict whether a contacted (patient, donor) pair at time t results in a donor
RESPONSE. This drives recommendation ranking (who to contact first).

Three fairly-compared models (same edge features throughout):
  - non_graph      : gradient-boosted trees on edge features only (strong baseline).
  - static_graph   : bipartite GraphSAGE embeddings (uniform neighbour aggregation).
  - temporal_graph : bipartite GraphSAGE embeddings with exponential time-decay
                     aggregation of PAST interactions (recent interactions weighted more).

Leakage control: node embeddings are computed ONLY from training-period responded
edges; validation/test edges never enter the aggregation graph. Split is chronological.

Implemented in pure PyTorch (scatter via index_add_) so it runs on CPU without
torch_geometric's native dependencies. The architecture is intentionally small -
the data does not justify a large model (Part 3/16 guidance).
"""
from __future__ import annotations

from datetime import date
import numpy as np
import pandas as pd
import torch
import torch.nn as nn

from .compat import BLOOD_GROUPS
from . import config as C
from .evaluation import (classification_metrics, ranking_metrics_per_query,
                         aggregate_ranking)

EDGE_FEATURES = ["distance_km", "days_since_last_donation", "donor_rested_ratio",
                 "donor_prior_donations", "donor_recent_requests",
                 "donor_prev_accept", "season", "eligible_spacing"]
_REGIONS = C.REGIONS


def _onehot(val, vocab):
    v = np.zeros(len(vocab), dtype=np.float32)
    if val in vocab:
        v[vocab.index(val)] = 1.0
    return v


def _node_features(patients, donors):
    """Return (id->index maps, patient feature matrix, donor feature matrix)."""
    p_ids = patients["patient_id"].tolist()
    d_ids = donors["donor_id"].tolist()
    p_index = {pid: i for i, pid in enumerate(p_ids)}
    d_index = {did: i for i, did in enumerate(d_ids)}
    pf = []
    for r in patients.itertuples():
        pf.append(np.concatenate([_onehot(r.region, _REGIONS),
                                   _onehot(r.blood_group, BLOOD_GROUPS)]))
    df_ = []
    nprior = donors["n_prior_donations"].to_numpy(float)
    nprior_n = (nprior - nprior.mean()) / (nprior.std() + 1e-6)
    for i, r in enumerate(donors.itertuples()):
        df_.append(np.concatenate([_onehot(r.region, _REGIONS),
                                    _onehot(r.blood_group, BLOOD_GROUPS),
                                    [nprior_n[i]]]))
    return p_index, d_index, np.array(pf, np.float32), np.array(df_, np.float32)


def chrono_split_edges(responses, val_frac=0.2, test_frac=0.2):
    r = responses.sort_values("date").reset_index(drop=True)
    n = len(r); nt = int(n * test_frac); nv = int(n * val_frac)
    return r.iloc[:n - nv - nt].copy(), r.iloc[n - nv - nt:n - nt].copy(), r.iloc[n - nt:].copy()


class BipartiteSAGE(nn.Module):
    """Two-layer bipartite GraphSAGE-mean producing patient & donor embeddings."""

    def __init__(self, p_in, d_in, n_p, n_d, hidden=32, layers=2, id_dim=16):
        super().__init__()
        # Learnable node-ID embeddings let the GNN recover latent collaborative factors
        # from the interaction structure (not available to the tabular baseline).
        self.p_id = nn.Embedding(n_p, id_dim)
        self.d_id = nn.Embedding(n_d, id_dim)
        self.p_proj = nn.Linear(p_in + id_dim, hidden)
        self.d_proj = nn.Linear(d_in + id_dim, hidden)
        self.layers = layers
        self.p_update = nn.ModuleList([nn.Linear(2 * hidden, hidden) for _ in range(layers)])
        self.d_update = nn.ModuleList([nn.Linear(2 * hidden, hidden) for _ in range(layers)])
        self.act = nn.SiLU()
        self._pa = torch.arange(n_p)
        self._da = torch.arange(n_d)

    def forward(self, pf, df_, edge_p, edge_d, edge_w, n_p, n_d):
        hp = self.act(self.p_proj(torch.cat([pf, self.p_id(self._pa)], 1)))
        hd = self.act(self.d_proj(torch.cat([df_, self.d_id(self._da)], 1)))
        w = edge_w.unsqueeze(1)
        for li in range(self.layers):
            # donor -> patient messages (mean, weighted)
            msg_p = torch.zeros_like(hp)
            deg_p = torch.zeros(n_p, 1)
            msg_p.index_add_(0, edge_p, hd[edge_d] * w)
            deg_p.index_add_(0, edge_p, w)
            msg_p = msg_p / (deg_p + 1e-6)
            # patient -> donor messages
            msg_d = torch.zeros_like(hd)
            deg_d = torch.zeros(n_d, 1)
            msg_d.index_add_(0, edge_d, hp[edge_p] * w)
            deg_d.index_add_(0, edge_d, w)
            msg_d = msg_d / (deg_d + 1e-6)
            hp = self.act(self.p_update[li](torch.cat([hp, msg_p], 1)))
            hd = self.act(self.d_update[li](torch.cat([hd, msg_d], 1)))
        return hp, hd


class LinkScorer(nn.Module):
    def __init__(self, emb_dim, n_edge_feat, use_graph=True):
        super().__init__()
        self.use_graph = use_graph
        d_in = n_edge_feat + (2 * emb_dim if use_graph else 0)
        self.net = nn.Sequential(nn.Linear(d_in, 64), nn.SiLU(),
                                 nn.Linear(64, 32), nn.SiLU(), nn.Linear(32, 1))

    def forward(self, edge_feat, emb_p=None, emb_d=None):
        x = edge_feat if not self.use_graph else torch.cat([edge_feat, emb_p, emb_d], 1)
        return self.net(x).squeeze(1)


def _standardize(train_X, *others):
    mu, sd = train_X.mean(0), train_X.std(0) + 1e-6
    return [( (x - mu) / sd) for x in (train_X, *others)]


def _agg_edges(train_resp, p_index, d_index, temporal, tau_days=120.0):
    """Build aggregation edges from TRAINING responded interactions only."""
    sub = train_resp[train_resp["responded"] == 1]
    ep, ed, ew = [], [], []
    if len(sub):
        tmax = max(date.fromisoformat(x) for x in sub["date"])
        for r in sub.itertuples():
            if r.patient_id in p_index and r.donor_id in d_index:
                ep.append(p_index[r.patient_id]); ed.append(d_index[r.donor_id])
                if temporal:
                    dt = (tmax - date.fromisoformat(r.date)).days
                    ew.append(float(np.exp(-dt / tau_days)))
                else:
                    ew.append(1.0)
    if not ep:  # no responded training edges -> empty graph
        return (torch.zeros(0, dtype=torch.long), torch.zeros(0, dtype=torch.long),
                torch.zeros(0))
    return (torch.tensor(ep, dtype=torch.long), torch.tensor(ed, dtype=torch.long),
            torch.tensor(ew, dtype=torch.float32))


def run_graph_models(bundle, seeds=(0, 1, 2), epochs=60, hidden=32):
    """Return (link_metrics_df, ranking_metrics_df) across the three models."""
    patients, donors, responses = bundle["patients"], bundle["donors"], bundle["responses"]
    p_index, d_index, pf_np, df_np = _node_features(patients, donors)
    tr, va, te = chrono_split_edges(responses)

    def feats(frame):
        return frame[EDGE_FEATURES].to_numpy(np.float32)
    Xtr, Xva, Xte = feats(tr), feats(va), feats(te)
    Xtr_s, Xva_s, Xte_s = _standardize(Xtr, Xva, Xte)
    ytr = tr["responded"].to_numpy(np.float32)
    yte = te["responded"].to_numpy(int)

    def idx(frame):
        return (torch.tensor([p_index[p] for p in frame["patient_id"]], dtype=torch.long),
                torch.tensor([d_index[d] for d in frame["donor_id"]], dtype=torch.long))
    tr_p, tr_d = idx(tr); te_p, te_d = idx(te)
    pf = torch.tensor(pf_np); df_t = torch.tensor(df_np)
    n_p, n_d = len(p_index), len(d_index)

    link_rows, rank_rows = [], []
    configs = [("non_graph", False, False), ("static_graph", True, False),
               ("temporal_graph", True, True)]
    for name, use_graph, temporal in configs:
        ep, ed, ew = _agg_edges(tr, p_index, d_index, temporal)
        for seed in seeds:
            torch.manual_seed(seed)
            sage = (BipartiteSAGE(pf_np.shape[1], df_np.shape[1], n_p, n_d, hidden)
                    if use_graph else None)
            scorer = LinkScorer(hidden, Xtr.shape[1], use_graph)
            params = list(scorer.parameters()) + (list(sage.parameters()) if sage else [])
            opt = torch.optim.Adam(params, lr=5e-3, weight_decay=1e-4)
            pos_w = torch.tensor([(ytr == 0).sum() / max(1, (ytr == 1).sum())], dtype=torch.float32)
            lossf = nn.BCEWithLogitsLoss(pos_weight=pos_w)
            Xtr_t = torch.tensor(Xtr_s); ytr_t = torch.tensor(ytr)
            for _ in range(epochs):
                scorer.train()
                opt.zero_grad()
                if use_graph:
                    hp, hd = sage(pf, df_t, ep, ed, ew, n_p, n_d)
                    logits = scorer(Xtr_t, hp[tr_p], hd[tr_d])
                else:
                    logits = scorer(Xtr_t)
                loss = lossf(logits, ytr_t)
                loss.backward(); opt.step()
            # eval
            scorer.eval()
            with torch.no_grad():
                if use_graph:
                    hp, hd = sage(pf, df_t, ep, ed, ew, n_p, n_d)
                    prob = torch.sigmoid(scorer(torch.tensor(Xte_s), hp[te_p], hd[te_d])).numpy()
                else:
                    prob = torch.sigmoid(scorer(torch.tensor(Xte_s))).numpy()
            m = classification_metrics(yte, prob)
            link_rows.append({"model": name, "seed": seed, **{k: m[k] for k in
                              ("roc_auc", "pr_auc", "precision", "recall", "f1", "brier", "prevalence")}})
            # ranking per request (group test edges by request_id)
            te2 = te.copy(); te2["prob"] = prob
            per_q = [ranking_metrics_per_query(g["prob"].to_numpy(), g["responded"].to_numpy())
                     for _, g in te2.groupby("request_id")]
            agg = aggregate_ranking(per_q)
            rank_rows.append({"model": name, "seed": seed, **agg})
    return pd.DataFrame(link_rows), pd.DataFrame(rank_rows)
