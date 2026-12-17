# Chronological integrity and reachability v1

Research only; no policy decision or production authorization. Review Cycle 1
is preserved verbatim in INDEPENDENT_REVIEW_CYCLE1.md. The evidence manifest
identifies original and reviewer archives and report; the full files are backed
up externally. Reviewer findings IR-001 through IR-016 remain separately tracked.
This cycle targets IR-003 through IR-006; other findings are not closed.

## Finite domain and independent checks

Three observations of one fact by one actor, fixed integer payloads, one or
zero correction edges per record, three targets, whole/x/y modes. Enumerate
10^3 edge assignments times six actor-index permutations (6,000 snapshots).
Separately attempt all 1,000 public three-observation sequences, including
rejected attempts, and collect exact states from three successful operations.
The coordinate oracle models earlier targets, uniqueness and policy-specific
whole/partial overlap. Restrict and Align remain distinct unresolved policies.
All six candidate identities must match v3. Compare raw restore acceptance,
acceptance intersected with a local backward-reference filter, and acceptance
intersected with global precedence feasibility. No core modification: these
are research filters, not new production implementations.

Necessary global precedences are actor-local acquisition order, within-kind
numeric ID order (fixed six-digit IDs in this domain), source-before-report,
correction-target-before-replacement, equivalence-target-before-delivery.
Check topological feasibility against brute permutation search of the same
edge relation; this checks the algorithm, not completeness of the relation.
Three additional two-actor/two-report cases test global dependence, including
an impossible cycle whose individual provenance chains are acyclic. No claim
of full global reachability or authenticated history: graph feasibility is
necessary, not sufficient. No new timestamp or persisted field is proposed.

Restart a second world after each event and compare exact serialized outcomes
with the uninterrupted world. Replay all 273 prior Stage 3 traces likewise.
Record restore rejection and any unexecuted suffix, compare atomic rejection,
and repeat complete evidence deterministically. The 6,000 snapshots are not
independent statistical trials. Full JSONL evidence is external; all rows are
hashed and first encountered representatives per discrepancy class committed.
These representatives are not globally minimized. Coverage is for the finite
model module only; the orchestration runner is not covered. No timing claims.

Remaining review work: structural provenance validation (IR-009), equivalence
and delivery identity (IR-007/008), JSON identity (IR-015), multi-edge and
same-event Align oracle (IR-010), witness assertions and evidence completeness
(IR-011/016), affected-path costs, budgets and migration/rollback (IR-012/013/014).
Preserve F001 independently; both F002 variants remain frozen research.
