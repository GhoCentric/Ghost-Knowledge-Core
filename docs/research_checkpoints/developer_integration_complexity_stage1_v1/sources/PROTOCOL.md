# Developer integration and complexity value — Stage 1
Frozen exploratory protocol, authored before device measurement.

## Question
When a competent single-fact knowledge ledger and the exact optimized Ghost
preview are extended to the same bounded set of requirements, what backend
integration code changes, what behaviors survive, and what extra runtime cost
is measured? This is a software artifact comparison, not a human productivity
study, adoption study, or commercial readiness qualification.

## Fixed starting point
Checkpoint 28fa02bf6fed78af32d2c932d520a2f1a4a4bf62; exact deployed Signal Run II
Python sources. Baseline Ghost class is extracted from that game's source with
its import; baseline conventional module is copied byte-for-byte. Ghost core/API
are copied unmodified; both systems start with their existing architecture.
Conventional is competent and can grow into a reusable library rather than
being forced to duplicate implementation for each domain. Stage 1 extends both.

## Requirements and result interpretation
- Baseline: selective reporting, distinct actors, conflict, partial correction,
  multi-hop provenance, idempotent exact retry, rejection atomicity, fresh restore.
- Extension: more than one registered fact, multi-field and multi-record
  corrections confined to one actor/fact, partial disclosure and continuation.
- Transfer: hazard and supply records in a different gameplay domain, same
  backend artifacts and shared policy, no further backend changes.
- The comparison contract restricts fields to strings, trusted internally
  produced same-version snapshots, known actor names, bounded positive traces,
  explicit correction targets, and unordered correction field lists normalized
  by both extended adapters. A separately retained raw Ghost API witness
  demonstrates reordered field lists can create an equivalent history record
  rather than an exact same-identity retry; this is not labeled a core defect.
- Case fixtures declare expected effects separately from backend outputs.
  Full normalized history (including source identity) and active views are
  compared after each command, plus explicit host decisions. Fact ownership
  across lineages is screened via explicit rejection witnesses, not exposed
  in the public view projection. Tests deliberately inject wrong history,
  incorrect host decision and no-op restore to check the oracle detects them.
- Scope excludes equivalence semantics in general, hostile input/save validation,
  migration, capacities, arbitrary nested payloads, and general formal proof.
  More capable features in either implementation are not counted as delivered
  value here. Both tested adapters must pass the frozen baseline.
- Source comparison includes raw and AST-normalized diff, AST statement and
  decision proxy counts. Ghost library size reported separately. No attempt to
  equate lines, changed lines or AI-assisted build time with human effort.
  Existing code is not charged as newly authored code. Shared host scenario and
  harness are counted separately. Reuse applies to this fixture, not all games.
- Timing is nine paired alternating runs of each bounded scenario (after a
  separate coverage run), per-call Python elapsed time, not FPS. Includes
  history/view, valid/rejected writes, save/restore (fresh constructor included);
  initialization separately. Report raw samples; benchmark results not gates.
  Tracemalloc is a separate run including bookkeeping and view calls, not
  process RSS or isolated backend allocations. No ranking or aggregate winner.
- Exact semantic / scope / protected regression / native demo checks required.
  Statement/branch coverage of new adapters and shared host policy measured and
  missing lines/branches retained. Runner/fixture coverage is diagnostic.
  Incomplete target coverage blocks qualification, not retention of evidence.
- No production promotion or package distribution; no public demo changes,
  no commit or push. Research checkpoint only after owner adjudication.
