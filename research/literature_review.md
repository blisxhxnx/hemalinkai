# HemaLinkAI — Literature Review

**Scope.** Transfusion-dependent thalassemia coordination; transfusion-demand and blood
forecasting; donor return/availability prediction; (temporal) graph learning for resource
allocation; fair allocation; uncertainty quantification and selective prediction;
responsible LLM communication; digital health in India.

**Integrity.** ✓ = verified against a primary source via live web search in this project
(URL/DOI given). (est.) = established work cited from knowledge; identifiers given but
**must be re-verified before submission**. No DOIs are fabricated. See `references.bib`.

---

## A. The real benchmark dataset
1. **Yeh, Yang, Ting — "Knowledge discovery on RFM model using Bernoulli sequence."**
   *Expert Systems with Applications*, 2009. DOI 10.1016/j.eswa.2008.07.018. **✓ verified.**
   Origin of the **UCI Blood Transfusion Service Center** dataset (748 donors, Hsin-Chu,
   Taiwan; Recency/Frequency/Monetary/Time → donated in March 2007). This is the real
   donor-return benchmark used in Module 2. It is **not** thalassemia and **not** a donor
   availability system — used only as a real donor-return baseline.

## B. Transfusion-demand / blood forecasting
2. **Wong et al. — "Predicting Future Blood Demand from Thalassemia Major Patients in Hong
   Kong."** *PLOS ONE*, 2013. PMC3859512. **✓ verified.** Forecasts population-level blood
   demand with a **generalized estimating equation (statistical, not ML)**; reports TM
   patients used up to ~9.5% of supply (2009). Motivates HemaLinkAI's gap: prior demand
   work is population-level and statistical, not **patient-level** ML with uncertainty.
3. **Blood supply-chain / inventory forecasting** (various, 2020–2026; e.g. supply-chain
   prediction papers indexed on thesai.org and arXiv:2506.12647). (est.) Operate at
   bank/inventory level, not individual transfusion windows.

## C. Donor return / availability prediction
4. **"Predicting Return Donor and Analyzing Blood Donation"** (Saudi blood-bank data
   2017–2018; data-mining classifiers). *IJACSA* 10(8), 2019. (est.; thesai.org). Return
   donor classification — cross-sectional, no temporal graph, no calibrated uncertainty.
5. **Random-Forest donor-retention studies (2023–2025)** and a **2025 *Lancet Haematology***
   study predicting returning donors' ferritin/haemoglobin. (est.) Donor-centric;
   none model the **patient–donor network** or fair allocation.
6. **2026 hybrid (SVR + LightGBM) donor-return model for mobile blood drives.** (est.)
   Location/time selection; still donor-level, not graph/allocation.

## D. (Temporal) graph learning
7. **Rossi et al. — "Temporal Graph Networks for Deep Learning on Dynamic Graphs."** 2020,
   arXiv:2006.10637. **✓ verified.** Framework for dynamic graphs as timed-event sequences.
8. **Hamilton et al. — GraphSAGE.** NeurIPS 2017, arXiv:1706.02216. (est.)
9. **Veličković et al. — Graph Attention Networks.** ICLR 2018, arXiv:1710.10903. (est.)
10. **Schlichtkrull et al. — R-GCN (relational/heterogeneous).** ESWC 2018, arXiv:1703.06103. (est.)
   HemaLinkAI's graph is a *bipartite patient–donor* link-prediction setting; we implement a
   compact bipartite GraphSAGE with time-decay aggregation (justified by data size).

## E. Fair resource allocation
11. **Jain, Chiu, Hawe — fairness index.** DEC-TR-301, 1984. (est.) We use Jain's index to
    quantify donor-utilisation equity.
12. **Hungarian algorithm (Kuhn 1955); min-cost flow.** (est.) Classical assignment methods
    used for the constrained allocation.

## F. Uncertainty quantification & selective prediction
13. **Angelopoulos & Bates — conformal prediction.** 2021, arXiv:2107.07511. (est.)
    Distribution-free intervals; basis of our forecasting intervals/tiers.
14. **Lakshminarayanan et al. — deep ensembles.** NeurIPS 2017, arXiv:1612.01474. (est.)
15. **Geifman & El-Yaniv — selective prediction.** NeurIPS 2017, arXiv:1705.08500. (est.)
    Basis of the abstention / risk–coverage analysis.

## G. Explainability
16. **Lundberg & Lee — SHAP.** NeurIPS 2017, arXiv:1705.07874. (est.) We use permutation
    importance + occlusion attribution (SHAP-compatible ideas) to avoid heavy deps; the
    explanations are associations, never clinical causation.

## H. Responsible LLMs / health communication
17. **Retrieval-augmented generation (Lewis et al.).** NeurIPS 2020, arXiv:2005.11401. (est.)
18. WHO / ethical guidance on AI in health (2021). (est.) Our communication module is
    template-first, consent-gated, non-coercive, and never auto-sends.

## I. Digital health & blood services in India
19. **e-RaktKosh** (MoHFW) — national blood-bank/availability portal. Public directories;
    authorised API access required for integration. We ship a clearly-labelled **mock**
    adapter only. (Documented, not scraped.)
20. **TIF — Guidelines for the Management of Transfusion-Dependent Thalassaemia.** (est.)
    Clinical context for simulation plausibility (regular RBC transfusions, individualised).

---

## Synthesis & gap
- Demand forecasting for thalassemia is largely **population-level and statistical**
  (ref 2); donor prediction is **donor-level and cross-sectional** (refs 4–6). Graph and
  uncertainty methods (refs 7–15) are mature in ML but **rarely combined** for
  patient–donor **coordination** under fairness and consent constraints.
- **No single study** (in this search) jointly addresses patient-level transfusion-window
  forecasting + donor-response prediction + a temporal patient–donor graph + fair,
  compatibility-constrained allocation + calibrated uncertainty/abstention, on a common
  reproducible testbed. HemaLinkAI targets that integration (see `novelty_statement.md`),
  while honestly reporting where components help only marginally (H3).
