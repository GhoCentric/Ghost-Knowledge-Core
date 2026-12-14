# Credible validator adversarial benchmark

The split-cost experiment showed that Ghost's strict restored-state validator is
separable from ordinary runtime operations and detected all 10 deliberately
shallow-control misses.

That did **not** establish that Ghost is unusually useful. The shallow control
was intentionally weak.

This experiment adds a stronger opponent: an independently written semantic
validator representing checks an experienced developer could reasonably derive
from the public snapshot/state contract.

The credible validator checks:

- snapshot, fact, and record schema,
- JSON-safe values,
- actor-index ownership consistency,
- record-id/kind consistency,
- source existence, actor ownership, and fact lineage,
- report subset/no-invention semantics,
- provenance cycles,
- whole and field supersession legality,
- equivalence constraints,
- observation provenance,
- exact counters.

It does not call Ghost's restore validator or private validation helpers.

A deterministic mutation corpus is generated from the state model itself across
ownership, schema, lineage, provenance, information flow, supersession,
equivalence, persistence, and JSON-safety fault classes.

The comparison reports:

- detection count by validator,
- detection by fault category,
- false positives on valid snapshots,
- validator implementation size/complexity,
- validation latency telemetry.

Competitive outcome is **not** a pass/fail gate. If the credible validator ties
or beats Ghost while remaining materially smaller or cheaper, that evidence
counts against the state-boundary assurance hypothesis.
