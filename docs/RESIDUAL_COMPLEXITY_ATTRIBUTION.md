# Residual complexity attribution

The flattened DIY correction candidate proved that Ghost's 54-test substantive
current-state correction contract does not by itself explain the full size of
`ghost_knowledge/core.py`.

This experiment attributes every AST statement and decision node in both:

- `ghost_knowledge/core.py`
- `research/diy_correction_flattened.py`

to one structural responsibility.

The categories are:

- input / JSON validation
- world-truth registry
- observation ingest
- report / provenance / delivery
- correction integrity
- view / query surface
- persistence / restore
- deterministic internal plumbing
- module scaffolding

The attribution is exhaustive. The analyzer fails if a production method is
unmapped or if attributed totals do not reconcile exactly to the raw AST
metrics.

This is not a product-value score. A large category may be valuable, redundant,
historical, or merely implemented differently. The result is a map for the next
experiment, not a winner declaration.

The key question is:

> What responsibility accounts for Ghost's residual structural complexity after
> the flattened DIY candidate already matches the 54-test substantive correction
> contract?
