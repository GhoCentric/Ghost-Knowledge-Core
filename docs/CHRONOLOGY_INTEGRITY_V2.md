# Chronological integrity v2 — mixed-history reachability and minimality

Research only; production source, API, version and existing contract unchanged.
Retains the v1 checkpoint and review findings. Neither F002 policy is selected.

## Domain
2,304 mutations of a five-record mixed seed (two facts, actor-index permutations,
multiple whole/field correction targets, equivalence target and source choices);
4 cross-actor provenance arrangements; 24 mutations of a genuinely equivalent
delivery; 6 independent equal-payload report mutations (IR-007); 6 mixed-kind
field-then-whole histories (F002). Total 2,344 cases per frozen implementation.
All 32 dependency subsets are measured among restore-accepted snapshots.
Brute permutations cross-check full graph feasibility. Reachability replay uses
only observed actor and numeric counter order to constrain enumeration, not the
proposed provenance/correction/equivalence edges. Reconstruct exact public
operations and compare serialized state; for equivalence, try nonempty subsets of
the target's field-correction requests. Replay a successful order with restore
after every event. This is bounded witness reconstruction, not a universal proof:
only the selected fact definitions, payloads, operations and request subsets are
considered. No assertion that all missing histories are impossible outside this
request space. No authenticated event history is inferred.

Per-case JSONL, deterministic repetition, first witnesses and subset totals are
preserved. The new graph model has a strict statement/branch gate; orchestration
is not covered by that gate. A synthetic chain/cycle graph-only scalability probe
reports seven timing samples and tracemalloc peak per case, not production latency
or RSS; timing is telemetry, not a winner or promotion gate. No new dependency.
Numeric suffix sorting avoids the fixed-width lexicographic assumption in v1.
All other review findings remain open; IR-007 is challenged, not repaired.
