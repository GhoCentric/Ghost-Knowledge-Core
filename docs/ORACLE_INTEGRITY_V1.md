# Independent oracle integrity v1 — research checkpoint, not promotion

Targets IR-010 (same-event overlap oracle) and IR-011 (coverage versus
assertions). Historical code/evidence remain unchanged. The old align oracle
checks prior whole corrections but omits the current record's own whole
corrections when evaluating partial edges. The corrected research oracle
includes both. It still relies on the Stage 2 label generator and assumes
well-shaped snapshots and meaningful actor-index order. No general
chronological or semantic claim follows from this local correction.

## Independent coordinates

Two earlier observation targets share actor and fact; a third observation
belongs to an unaffected actor. Two subsequent observation events each
select independently for both targets from none, whole, x, y, xy, and
both (whole+x). This gives 6^4 = 1,296 combinations plus four named
missing-field and repeated-field cases. The separate coordinate rule is
defined by each target's pair of selected modes, not by graph traversal,
production validators or Stage 2 labels. For snapshot policy, restrict
disallows whole/partial overlap; align permits earlier partial followed by
later whole, but not same-event overlap or whole followed by partial.
Neither policy is authorized for promotion. All other prior policy findings
remain open. There are no forward references, mixed provenance edges or
arbitrary graph claims in this domain.

Generate the full hypothetical snapshot even when an event is invalid.
Compare historical and corrected snapshot oracle decisions to the independent
coordinate rule, then execute exact restore admission, snapshot roundtrip
and current/all views when acceptance is expected. Separately replay both
live observation events from a valid fixture; if the first is rejected, the
second is evaluated against the unchanged model state. Check declared result
category, exact return ID, full snapshot identity, rejection atomicity,
current and historical views of the owner and an unaffected actor.
The six frozen policies retain their historical differences between runtime
and restore. Alignment is not credited for behavior outside this finite domain.

Re-evaluate the 5,526 historical Stage 2 label cases and require that both
historical oracle policy decisions remain unchanged on that original domain.
This is a specification replay, not a new replay of all historical production
cases. Expand to 1,300 novel cases per policy, 7,800 snapshots and 15,600 live
event attempts per run. Preserve both executions, exact per-row observations,
hashes, first discrepancy witnesses and all candidate source hashes.

## Mutation calibration and semantic coverage

Six isolated, deliberately faulty source variants are each evaluated on a
specific independently labeled witness: acceptance of same-event overlap,
duplicate whole edge, duplicate field, rejection of a valid multi-target
correction, incorrect return ID, and state mutation after rejection. Each
unmodified align control must pass that same witness and the mutant must
trigger the named assertion. The mutants are not candidate repairs and the
six chosen witnesses do not establish universal mutation-test adequacy.

Run the entire new semantic adjudication (including mutation calibration)
under branch coverage with actual on-disk candidate and mutant source files.
The exact semantic comparisons execute on those measured paths; controlled
errors are classified and checked rather than merely swallowed. Report the
actual branch and statement counts for each source file. The bounded experiment
does not claim 100% coverage of general-purpose production candidates or the
runner. Separately require 100% statement/branch coverage of the new
research predicate and a clean full current regression. No production edit,
winner, automatic promotion, performance claim or review closure.
