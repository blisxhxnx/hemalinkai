# HemaLinkAI — Explainability

## Methods (lightweight, dependency-free)
- **Global:** permutation importance (`hemalink/explainability.py::global_importance`) —
  shuffle each feature, measure metric drop. Model-agnostic.
- **Local:** occlusion attribution (`local_attribution`) — replace one feature with its
  population median and measure the change in the predicted probability for a single case.

We deliberately avoid SHAP to keep dependencies light on CPU; the occlusion approach captures
the same intuition (marginal contribution) without a heavy library.

## Typical findings (synthetic willingness model)
Most influential donor-response features: recent request fatigue (30-day window), days since
last donation (rested ratio), prior acceptance rate, distance, and blood-group scarcity —
consistent with how the simulation was built and with donor-behaviour literature.

## How explanations surface to users
Each recommendation returns a short, plain-language `explanation` list, e.g.:
"compatible B+ · 29.7 km · predicted response 0.78 · eligible (rested 140d) · consented".
These are **associations, not clinical causation**, and never include private clinical data.

## Guardrails
- Explanations never imply the AI approved a medical decision.
- Low-confidence predictions are shown with a reduced confidence tier (or withheld), so an
  explanation never lends false certainty.
- Feature attributions are computed on held-out data to avoid training-set optimism.

## Limitation
Permutation/occlusion ignore feature interactions and assume feature independence; they
indicate influence, not mechanism. Causal interpretation is out of scope.
