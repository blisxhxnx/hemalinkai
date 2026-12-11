# HemaLinkAI — Robustness Study

## Missing records (forecasting)
Features `std_interval`, `trend`, `recent3_mean` randomly blanked and median-imputed:

| % missing | RF MAE | baseline (last_interval) MAE |
|---|---|---|
| 0 | 3.49 | 4.01 |
| 10 | 3.51 | 4.01 |
| 20 | 3.53 | 4.01 |
| 30 | 3.57 | 4.01 |

RF degrades by only ~2% at 30% missing and remains well below the naive baseline — **H6
supported**.

## Other stress scenarios (built into the simulation)
The generator injects, and the pipeline is evaluated under:
- **Donor temporary unavailability** shocks (≈5% of contacts).
- **Rare blood-group scarcity** (fewer compatible candidates → lower match success).
- **Geographical spread** (distance penalises response; local pools preferred).
- **Donor fatigue** (30-day rolling request window suppresses response).
- **Abrupt transfusion-interval changes** (≈5% of events).

## Honest limits
Robustness is measured on the **synthetic** distribution. Distribution shift to real
operations is untested; the uncertainty/abstention layer is the intended safeguard, not a
guarantee. See `limitations.md`.
