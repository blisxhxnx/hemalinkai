# HemaLinkAI — Ablation Study

Ablations are embedded in the module comparisons (each removes one component).

## Graph representation (M3)
| Variant | Removed | MRR | PR-AUC |
|---|---|---|---|
| temporal_graph | — (full) | 0.738 | 0.526 |
| static_graph | temporal edge weighting | 0.740 | 0.526 |
| non_graph | node embeddings / graph structure | 0.734 | 0.523 |

**Finding:** graph structure adds a small ranking gain (MRR +0.004–0.006); temporal
weighting adds ~nothing over static at this scale. The graph is **not** load-bearing here.

## Allocation fairness (M4)
| Variant | Removed | Jain | Success | Unique donors |
|---|---|---|---|---|
| hungarian_fair | — | 0.758 | 0.197 | 603 |
| hungarian_eff | fairness penalty | 0.593 | 0.207 | 550 |
| prob_greedy | joint optimisation | 0.597 | 0.205 | 533 |
| greedy_nearest | predicted willingness | 0.556 | 0.100 | 393 |

**Finding:** predicted willingness is the biggest lever for success (0.100→0.205); the
fairness penalty is the biggest lever for equity (0.593→0.758) at a small success cost.

## Uncertainty (M5)
Removing selective prediction (using all predictions) raises error vs abstaining on the
least-confident 20%: donor-task accuracy 0.908 (full) vs 0.969 (retain 80%). The abstention
component contributes measurably to reliability.

## Takeaway
The **willingness model + fairness-constrained allocation + selective prediction** are the
components that demonstrably contribute. The **temporal graph** does not, at this data
scale, and we report that honestly rather than inflating it.
