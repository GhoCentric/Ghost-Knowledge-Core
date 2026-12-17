# Hardening qualification v3

Research only. Historical attribution is replayed from ecc0e01 with pinned
core, flattened comparator, attribution implementation and original test blobs.
The original constants (483/181 and 266/100) remain mandatory for that replay.
The live test independently counts current source AST nodes, retains exact
attribution, unmapped-symbol, category and fixed flattened-comparator checks.
No behavioral test is removed or waived. The historical replay is a separate
mandatory preflight for subsequent promotion, not an automatic part of pytest.

Six isolated candidates retain exact v2 source hashes and bounded outcomes.
Re-run all current tests plus a temporary policy-specific witness test that
replays the full bounded snapshot and public-operation corpus under coverage.
Full core statement/branch coverage is a qualification requirement; uncovered
paths are evidence, not authorization to publish a production repair. Matched
telemetry compares common valid report/view/restore work with identical input,
output hashes, alternating candidate order and repeated measurements; Python
tracemalloc peak is not process RSS. No performance budget is preapproved.
Candidate B's actor-index chronology assumption remains unresolved. No policy
selection, independent review or production promotion is authorized here.
