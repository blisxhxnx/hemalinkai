# HemaLinkAI — Novelty Statement

## Candidate contributions considered
1. Patient-level transfusion-window forecasting with calibrated uncertainty.
2. Temporal patient–donor graph for response/match prediction.
3. Fair, compatibility-constrained donor allocation.
4. An integrated uncertainty-aware allocation framework (UTPDRA).

## Honest assessment against prior work
- (1) is **novel in framing** (patient-level + conformal intervals + abstention) vs
  population-level statistical demand forecasting (Wong et al. 2013), but the *methods*
  (RF/XGBoost + conformal) are standard. Improvement over naive baselines is **modest**
  (MAE 3.48 vs 3.76).
- (2) temporal graph link prediction is well established (TGN, GraphSAGE). On our data it
  adds only a **marginal** gain over strong tabular features (H3). Not a standalone novelty.
- (3)/(4) the **integration** — joint forecasting + willingness + temporal graph +
  fairness-constrained allocation + calibrated abstention, with hard clinical/consent
  constraints and human-in-the-loop — is, to our knowledge and this review, **not available
  as a single reproducible framework** for thalassemia transfusion coordination.

## Primary contribution (defensible)
**An integrated, uncertainty-aware, fairness-constrained patient–donor allocation framework
(UTPDRA) with a reproducible simulation testbed and a real donor-return benchmark**, where
compatibility, consent, and donation-spacing are *hard constraints* and the model never
authorises medical decisions.

## Supporting contributions
- A **fairness–efficiency** analysis showing fair allocation raises Jain's index 0.59→0.76
  for a small success cost (quantified trade-off).
- A **selective-prediction** layer that measurably reduces error by abstaining (H5).
- An **open, seed-controlled synthetic generator** with injected realism (fatigue,
  seasonality, scarcity, missingness, latent collaborative structure) for reproducible study.

## Explicitly NOT claimed
Not "first AI blood platform"; not clinically validated; not superior where evidence is
weak (we report H3's marginal result and H1's modest margin). No real patient/donor data
beyond UCI; no real-world deployment outcomes.
