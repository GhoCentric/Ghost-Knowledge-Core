# Formal Contract Extraction — Stage 3

Research-only. Predecessor: `eb9fa6da6ab0893b934549f61b15c264e754c2b0`.
Production, public API, baseline tag, previous research and validators are frozen.
The product constitution remains the source of intent. No promotion is authorized.

## Questions and bounded domain

Test public operations from a fresh world, not mutations of saved snapshots.
The independent specification declares outcomes before invoking Ghost. A small
relational projection specifies the exact expected records, fact table, owner
index, counters, returned IDs and observable views. It is not an alternative
production runtime and imports no Ghost or credible validator code.

- 256 traces: two successive corrections of the same listener-owned record;
  each operation independently chooses observe or report and one of eight
  modes (none, x, y, whole, missing field, foreign owner, foreign fact, absent
  target). Each correction uses a distinct payload. A rejected first step
  leaves the state unchanged before the second step.
- 17 additional traces: exact report retries (plain, partial, correction,
  equivalent), unauthorized speaker, invented payload, reenrichment, ancestor
  return, unknown source/fact, empty observation, duplicate fact, explicit
  relay, source-local correction, independent conflict, same-event overlap,
  and recovery after rejection. Every trace starts with eight explicit public
  events creating two facts, four observations, and a two-hop relay.
- 273 traces; 2,719 planned steps, including the repeated base events. Of the
  planned steps, 2,420 are new fact/record appends, 294 controlled rejections,
  four exact retries and one additional equivalent delivery. These are
  independently specified expectations, not measured candidate outcomes.

The selected domain uses scalar integer record payloads, known IDs and four
actors. Actor-local views are compared with provenance disabled, with and
without current-only filtering; provenance is checked in exact snapshots.
The prior Stage 2 snapshot profile independently checks expected and actual
states. Every observed post-event state is also submitted to the frozen
credible snapshot validator and Ghost restore after strict JSON serialization.
The credible validator is not a competing runtime or a transition oracle.

## Transition obligations

- Explicit host authority: fact registration alone grants no actor knowledge;
  observations/reports create exactly the declared records, no other facts or
  records, no invented fields and no changes to uninvolved actors.
- History: previously stored records and payloads are immutable. Expected
  snapshots include actor indexes, counters, fact metadata and all lineage.
- Rejection: KnowledgeError must leave the exact snapshot unchanged.
- Retry: return the expected existing record and change nothing.
- Locality: compare all four actors' historical and current views before and
  after each event; compare all views to the independent expected projection.
- Persistence: exact JSON roundtrip, restore and views; preserve original state
  across read/restore checks. Record restore rejection separately.

## Correction ordering is a specification question

Stage 2's existing v4 restore profile forbids whole/field overlap for a target.
The Stage 3 expected admission policy preserves that profile in either order.
The public product text does not unambiguously settle whether a later whole
correction of a partially superseded record should be permitted. A runtime
acceptance followed by restore rejection is a persistence inconsistency even
if future policy allows the transition. Record the conflict, not a presumption
that either the runtime or the restore rule is the correct repair target.
Do not change either without explicit promotion review.

## Evidence and limitations

All steps are logged externally with prefix history, expected and actual
state/view, return values, errors, obligation sets and state digest. Stop a
trace at its first discrepancy, then run the remaining independent traces;
report unexecuted suffix length. Unexpected exceptions stop the experiment
and preserve the witness instead of being counted as controlled rejections.
Repeat the complete adjudication and require identical canonical evidence
hashes and summary. All disagreements and bounded representatives are
committed in the result JSON; rank by prefix length, record count, serialized
size and case ID within issue/profile/operation groups, not globally minimized.
No comparative winning threshold. A model-consistency failure, nondeterminism,
regression, integrity or scope violation blocks publication. Exact coverage is
for the new model/projection module, not the inline runner. This is not a
universal proof, full history model, cross-language proof, exhaustive operation
space, legacy migration test, malformed-input test, or performance benchmark.
