# Runtime boundary integrity v1 — research checkpoint, not promotion

Follow-up to IR-009, F001 and structural integrity v1. The previous checkpoint
found eight uncontrolled runtime TypeErrors among ten malformed calls per
frozen implementation. The root issue is not exception handling alone:
observe/report/truth perform dictionary membership before validating certain
IDs; correction normalizers construct sets before validating element types.

## Experimental coordinates

Cross six hash-pinned frozen implementations with three runtime modes:
direct (unchanged), type-first (exact anchored source delta in isolated
modules), and shared preflight (research dispatch before the unchanged
operation, reusing structural_integrity.identifier and id_list). The latter
checks only reference shape, not state, semantics, or payload validity.
It delegates other validation to the original operation. The former adds
three existing ID checks and moves the duplicate tests behind element type
validation. Neither catches and converts arbitrary exceptions. The runner
records uncontrolled exceptions under their actual class. The shared model
is not a proposed public API; its dispatch is an isolated test seam.

Each row is a correctly bound call over a fresh public-operation relay
fixture. 260 cases per policy (10 previous witnesses, 112 other malformed
references including mixed defects, 82 other invalid arguments, 15
relational negatives, 26 valid controls and 15 unresolved view-flag
truthiness probes). Each case executes all three modes; 4,680 primary calls
per run, excluding setup, observation and continuation calls. Every row
preserves state digest, counters, actor views, arguments and exact result
or exception class/message. Every mode then performs a fixed disjoint
continuation; test delivery retry, exact restore and matching post-restore
next operation versus the uninterrupted continuation. Compare rejected
calls against a no-call continuation control, not just a counter. The
valid and other unaffected controls compare exact per-policy outputs,
snapshots (canonical SHA-256), actor views, and continuation. Strict
prior-case totals are reproduced from the committed structural result.

The type-first candidate changes error precedence for malformed calls that
have multiple defects. Acceptance and contract error category are tested
for malformed references; message parity is not required there. Exact
error-message parity is tested for the other unaffected controls. The
research predicate classification is checked against independently enumerated
families; duplicate and unknown IDs are well-shaped and remain delegated.
No flag policy is imposed. No semantic or chronological policy is selected.
No universal exception safety is claimed: bounded ordinary decoded JSON
arguments only; no Python signature binding errors, custom/hostile objects,
non-JSON payloads, cyclic objects, resource exhaustion or arbitrary nesting.

Source metrics distinguish the type-first core change from the untouched
shared-preflight core and the separate research predicate. They are not a
complete cost comparison: wrapper dispatch, dependency and runtime overhead
are not accounted for in core statement counts. No performance superiority
or architecture winner is inferred. Later integrated qualification must
measure all relevant code and costs before any promotion.

Production files, previous evidence, tag, and contract remain unchanged.
All experimental evidence and repeat hashes are preserved. A successful
checkpoint does not authorize production promotion or close independent review.
