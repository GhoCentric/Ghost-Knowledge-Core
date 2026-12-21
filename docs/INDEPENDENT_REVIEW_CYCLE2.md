# Ghost Knowledge Core
## Independent Cycle 2 contract and engineering review

**Date:** December 21, 2026  
**Review checkpoint:** `d6991bc091bd2c747bf235139520875bf5ce15fe`  
**Actual release:** v0.0.12, commit `f8eef2a844aa271c90e5e3f6fbbc3f4e97c8a94e`  
**Reviewed candidate:** `research/release_candidate_v5.py` (isolated native V5, not published)  
**Independent decision:** HOLD the current candidate for a small, specified correction-and-preview qualification step. Proceed with disposable internal gameplay prototyping now.  
**Production authorization:** NONE. No repository modification.

## 1. Executive determination

Cycle 2 is a substantial improvement over Cycle 1. The development team has not merely added tests around the original witnesses. It has selected a coherent restrict-first contract, combined actor/counter/provenance/correction/equivalence dependency validation, implemented typed payload equality and distinct ordinary/equivalent delivery identity, preserved old evidence, and introduced an explicit V5 persistence boundary. These are appropriate changes to the existing product, not expansion into an unrelated state engine.

Independent reproduction is unusually strong: I verified the archive and full Git history, reran the complete protected suite, reproduced the earlier 22 failures and their eventual resolution, reproduced native V5's three deliberately different literal version assertions, measured exact candidate coverage independently, reproduced the frozen finalization and oracle results, and replayed all five operational workloads. I also built a separate finite correction oracle and new public-operation/snapshot counterexamples.

**The current static candidate is not yet sufficiently mature to distribute as a developer preview that promises dependable persistent state.** Two newly demonstrated acceptance defects directly concern delivery identity, and the record-ID format has a deterministic continuation failure at the millionth record of either kind. The latter can be prevented by fixing canonical ID validation or enforcing a pre-admission record limit. Migration and rollback must be explicit rather than left to the integrator to discover. None of these issues requires a new architecture.

| Decision | Independent verdict |
|---|---|
| F001 targeted provenance repair | Supported within the stated boundary |
| F002 restrict-first policy | Supported; owner decision documented, independently reproduced |
| Alignment policy | Not a release candidate; preserve research only |
| Static V5 as research implementation | Mature enough for focused qualification and internal prototype work |
| Bounded external developer preview today | HOLD for finite conditions in section 11 |
| Commercial gameplay integration | Not demonstrated; requires actual integration and developer/gameplay value evidence |
| Production merge, release, or promotion | Not authorized |

Do not treat this as a rejection of the design. The defects are concentrated at persistence and adapter boundaries; the original architectural value proposition remains credible. I recommend one focused closing cycle, not indefinite mathematical exploration. A disposable Python gameplay prototype may start immediately in parallel; its saves and integrations must not be advertised as supported.

## 2. Scope, identity and evidence integrity

I first read REVIEW_REQUEST.md, RELEASE_READINESS.md, REPRODUCE.md, the embedded complete Cycle 1 review (cycle1/GKC_Cycle_1_Independent_Review.md, identical 57,298-byte document also tracked as docs/INDEPENDENT_REVIEW_CYCLE1.md), and MANIFEST.json. I treated the team's release-readiness statement as claims to verify. Authority is PRODUCT_CONTRACT.txt; the prospective policy and limitations are documented in docs/FINAL_CONTRACT_ADJUDICATION_V1.md and docs/RELEASE_CONTRACT_FINALIZATION_V1.md. A research checkpoint is not an authorized release.

### 2.1 Integrity checks (executed)

| Check | Result |
|---|---|
| Received outer archive SHA-256 | `ccbaded7156eb334f0ee0eb9fa5d5ab52c0cc165ead38ef86a43f88aba4b11f0` |
| ZIP CRC and member path checks | Pass; 448 unique members, no absolute or parent-traversal paths |
| Manifest sizes and SHA-256 | 447/447 exact; no missing or extra files other than manifest |
| Git bundle | `git bundle verify` passed after disposable clone; complete history, main and tag refs |
| Git object integrity | `git fsck --full` passed, no reported defects |
| Archived tree vs cloned tracked tree | 219/219 files byte-exact |
| Actual release source | SHA-256 `bb19bc4f0c91d8f63be84c3f4b9c41b4c215752c185bf38401a4ecf16c5c929f`, exact tag/source match |
| V5 candidate | SHA-256 `e116cda53e6c13d7a7e4b0edbd081e881fcfd1dfd5e58fec9ddd74fedeb7a9c7`, exact committed result match |
| Original evidence artifacts | All 202 digests verified against archive files AND the ledger objects at the respective commits |

Ledger provenance, verified count per checkpoint: 26b4873: 0 (explicit gap: no usable early hash map); 24b901e: 6; 87210b3: 5; 73463c8: 10; cb10f88: 10; a8a1641: 11; 63455e7: 14; cba1d66: 18; b0f272e: 13; 1b11ad3: 28; a8dbbf8: 31; 459296c: 31; caa919e: 13; d6991bc: 12. Total 202. I checked the exact file-name/digest pair within the committed ledger, not just an exporter restatement. Missing raw files listed in metadata/evidence_inventory.json remain missing; I do not infer their contents. No separate trusted outer digest was supplied for comparison; internal consistency and Git content identity are established, not a third-party signature or remote authentication.

The historical tag object is 841bc53def423a71923f7684ae0af2d510c26492; the peeled commit is f8eef2a. The bundle starts at that v0.0.12 baseline, not the genuine v1-v3 schema development history. Protected main has two intervening performance commits (f0a7f94 and f7fb052), including actor-local correction indexing. Cycle 1 baseline and current protected core are unchanged relative to 0fbd954; historical release differs by 38 diff lines in core (20 additions, 18 deletions). Do not assign historical-to-V5 speedups exclusively to integrity repairs.

### 2.2 Materials actually inspected and executed

- Constitutional/product boundary: PRODUCT_CONTRACT.txt; component contracts; roadmap promotion gates; research-to-gameplay roadmap; final contract decision; release finalization; migration, structural/runtime, oracle, chronology and operational methodology documents.
- Actual sources: protected core, tagged release core, static V5 (all operations and validation helpers), generated-candidate construction and reconciliation, chronology graph/replay, correction oracle and mutation calibration, migration fixtures, finalization and targeted replay, operational workload/attribution and adapter, Python reference/HTTP bridge, Unity client and package metadata.
- Tests: original direct-core cohort, V5 native test file, oracle/coverage and operational test models; archived candidate injection scripts, preserved XML/logs and exact test names; complete protected test execution.
- Evidence: manifest, tracked tree, bundle, committed ledgers and raw artifacts, results for chronology, structural, runtime, semantic, oracle, migration, integrated, targeted, compatibility, finalization and both operational checkpoints. Reproduced selected experiments described below; did not manually audit every unrelated comparator/demo or execute the phone-side scripts that commit/push.

All code was read from the supplied archive and run in a disposable clone. No tracked changes, commits, release/tag changes, or remote actions. Python 3.12.16, pytest 9.2.0 and coverage 7.18.0 locally; preserved phone platform Android 17 aarch64, Python 3.13.13. Different environment means timing is contextual. The baseline run had two preserved runpy warnings and one local pytest-plugin deprecation warning; isolated candidate runs disabled plugin autoload.

## 3. Independent reproduction and quality of the evidence

### 3.1 Executed regression and coverage

| Test/experiment | Preserved expectation | Independent outcome |
|---|---|---|
| Protected main full suite | 394 pass | 394 pass (3 local warnings) |
| Earlier targeted candidate, original 127 tests | 105 pass, 22 fail | 105 pass, 22 fail |
| Reconciled generated candidate, same tests | 127 pass | 127 pass |
| Static candidate V4 facade | 127 pass | 127 pass |
| Static native V5, unchanged original tests | 124 pass, 3 version assertions fail | 124 pass, identical 3 fail |
| New native V5 contract tests | 6 pass | 6 pass |
| Combined static candidate coverage | 618 statements / 420 branches, exact | 618/618 and 420/420, no missing or partial branches |
| Operational attribution tests | exact | 2 pass, 84/84 statements, 12/12 branches |
| Frozen finalization experiment | identical counts and chronology | Pass twice (one under coverage), exact native raw result digest |
| Oracle calibration | six selected mutants detected | All six detected; exact raw digest and counts match committed result |
| Independent new finite correction grid | no prior expectation supplied | 2,401 coordinates, 49 expected/actual accepts, 0 disagreements |
| Operational semantic replay | five profiles | 15/15 profile-mode runs matched prior semantic object |

The combined coverage is exact on the measured static module, not on every dependency or possible input; pytest branch coverage is not condition coverage or a proof. Coverage was collected across native tests, unchanged direct tests under V4 facade and native V5 (including intended failures), and the semantic finalization runner. The runner tests more than branch execution: admission, exact canonical state, views, restore, continuation and typed payloads. The new independent probes demonstrate why this still cannot be called universal correctness.

Git diff 0fbd954..HEAD -- tests shows only 14 new files and 726 insertions; no changes to pre-existing direct tests. This directly addresses concern about weakening regressions. The original 22 failures were not harmless merely because the targeted gate passed: the generated preflight changed error messages and rejected legacy inputs. The preserved and reproduced failure nodes cover malformed field maps, provenance cycles, ten top-level diagnostics, actor/record/fact shape paths, malformed V2 record, and migration. The reconciliation restores the old validation route and adds guarded structural handling; original message expectations pass. The three native failures are specifically:

- tests/test_partial_supersession.py:88, test_partial_supersession_survives_snapshot_restore_and_migrates_v2 (assert 5 == 4).
- tests/test_snapshots_restore.py:281, test_restore_migrates_empty_v1_snapshot (assert 5 == 4).
- tests/test_supersession.py:74, test_restore_migrates_v1_snapshot_to_unsuperseded_v2_records (assert 5 == 4).

tests/test_release_contract_v5.py:67-97 replaces the version expectations in separate native tests, including exact current views, field reset and legacy whole reset. It does not rewrite or skip the originals. The facade is a white-box subclass with SNAPSHOT_VERSION=4 in research/release_contract_finalization_experiment.py:13-14. It is not a compatibility release or downgrade utility.

### 3.2 Frozen finalization and oracle

The exact raw native result hash matches the recorded finalization result; the two local run versions also match each other. Selected reproduced totals (from research/release_contract_finalization_experiment.py and result JSON):

| Domain | Tested | Accepted / outcome |
|---|---:|---|
| Targeted chronology V4 input | 2,344 | 53 |
| Targeted chronology native V5 input | 2,344 | 53 |
| Native reachable continuation | 53 | 53 pass |
| Structural V4 inputs | 1,314 | 11 accept |
| Structural V5 inputs | 1,290 | 11 accept |
| Authentic release-generated scenarios | 13 | 12 accept, field_then_whole rejects |
| Typed-invalid release-generated save | 1 | Reject |
| Prior graph-feasible unreached witness | 1 | Reject |
| Synthetic legacy states and their continuation | 12 + 12 | All accept, normalize as specified |
| Native payload cases | 768 | All pass |
| Native typed retries | 8 | All pass |
| Native plain/equivalent delivery order | 2 | Both pass |
| Native gameplay | 1 | Pass |

Chronology model (research/chronology_integrity_v2_experiment.py:21-52, 54-82, 89-111) enumerates small fixed seeds, actor-index permutations and selected correction, provenance and equivalence mutations. It checks graph feasibility against permutation enumeration and probes actual runtime reachability, including restore-between-steps. On 2,344 coordinates, 497 graph-feasible (before semantic validation); baseline: 236 restores accepted, 54 graph-feasible accepted, 54 reachable, 1 feasible accepted unreachable, 1 reachable restore rejection and 1 reachable continuation failure; targeted: 53 accepted, 53 reachable, 0 for all three discrepancies. These are coordinate counts, not independent statistical trials. The equivalent subset search only enumerates field combinations as defined by the chosen witness and runs candidate public operations: useful operational oracle, not an independently derived full semantic specification.

The corrected oracle at research/oracle_integrity.py:19-33 now tests current whole edges as well as earlier whole edges. The independent coordinate rule at :36-49 checks per-target restrictions for two events; the experiment enumerates 1,300 coordinates per candidate (7,800 across six), 2,600 runtime steps per candidate; restrict snapshot 121 expected accepts / 1,179 rejects and align 196 / 1,104. The previous align oracle disagrees on 93 coordinates in each align variant. I reproduced the exact raw hash and all six mutation-calibration detections: same-event overlap, duplicate whole, duplicate field, over-reject multi-target, wrong return ID, rejection mutation. This legitimately repairs IR-010 and strengthens IR-011; the selected source mutants calibrate those assertions, not every validator property. The old formal model is deliberately frozen and may still encode the earlier policy; do not use it as the universal V5 oracle.

Independent cross-check: I constructed four same-actor observations, fixed their actual insertion/counter order, assigned each one either no correction or a whole/x-field correction to any of the other three records (7^4 = 2,401). A separate integer-coordinate rule admits only references to earlier records, at most one edge per target (because only field x is selected, whole and x exclude one another). V5 accepted exactly the 49 expected cases. This is deliberately narrower than the multi-target corpus but independent of production predicates. It supports the correction invariant without pretending to prove every mixed graph.

## 4. Cycle 1 finding-by-finding disposition

The following reassesses all original IDs. "Resolved within bounds" means the selected defect was reproduced and is corrected for the stated contract/domain; it is not a claim of comprehensive proof. "Partially addressed" identifies remaining material obligations; "open" means not yet resolved. The original severities are retained for traceability.

| Cycle 1 ID / severity | Cycle 2 disposition | Evidence / residual |
|---|---|---|
| IR-001 High | Resolved within bounds | V5:315-329 missing-ancestor check. All six record-map permutations of a missing ancestor reject with KnowledgeError. |
| IR-002 High | Resolved within bounds | V5:437-458 restrict, :837-859 restore. Field-then-whole rejected atomically; accepted prior state restores. |
| IR-003 Blocker | Resolved within bounds for selected policy | Align retired; V5:108-124,155-164 validates five edge classes, not local position alone. Original impossible chronology rejected. |
| IR-004 High | Resolved within bounds | Circular partial corrections reject in independent execution; graph includes field edges. |
| IR-005 High | Resolved within bounds | Mixed correction cycle rejects; both edge types included. |
| IR-006 High | Resolved within bounds | Forward target contradicts actor/counter ordering; independently rejected. Residual ID continuity finding C2-003. |
| IR-007 High | Partially addressed | Ordinary fabricated marker rejected by V5:126-148. Necessary witness is not sufficient in same-source exact-retry case C2-002. |
| IR-008 Medium | Resolved within chosen policy; residual C2-001/002 | Ordinary and equivalent reports distinct, semantic subsets may collapse by explicit choice. Independent plain/late retry succeeds. Restore ordinary duplicates still accepted. |
| IR-009 High | Resolved within decoded JSON bounds | New type checks and guarded restore; 18 missing/malformed ancestor permutations controlled. Arbitrary nesting/custom mappings not assured (C2-004). |
| IR-010 Medium | Resolved within bounds | Corrected same-event align oracle; 93 old disagreements per align variant; six mutants killed, reproduced. |
| IR-011 Medium | Resolved within measured scope | Combined coverage includes semantic adjudication, not only swallowed exceptions; exact independently reproduced. New witnesses outside corpus. |
| IR-012 Medium | Partially addressed | Workloads now exercise both correction paths, relays, retries, actor histories and restore; affected-path cost measured. Preview-specific budget not yet chosen. |
| IR-013 High | Partially addressed | Actual release saves, explicit V5 boundary and typed rejection demonstrated; operator procedure, genuine legacy policy and post-backup recovery pending. |
| IR-014 Medium | Partially addressed | Exact historical ledger preserved, standalone source and measured delta available; no preapproved budget. No architectural bloat demonstrated, but opportunity for small validator simplification. |
| IR-015 High | Resolved within decoded JSON bounds | V5:11-40,202-213 and typed equality at all relevant paths; bool/number rejected, numeric int/float matching and retry verified. |
| IR-016 Medium | Resolved for protected Python suite | Full tracked tree and integration deps now present; 394 pass. Native V5 bridge and C#/engine qualification remain separate. |

### 4.1 Strongest architectural improvement

Actor-local order by itself cannot establish global chronology. V5's edges(s) creates actor adjacency, same-kind counter order, provenance-source-before-report, corrected-target-before-replacement, equivalence-target-before-delivery. Topological sorting checks the union for cycles. This is the right inexpensive *necessary* invariant; it rejects the old correction cycles without separate algorithms for each cycle type. There is no need for timestamps or a history database.

Restore still independently validates ownership, fact, payload, relation uniqueness and provenance cycles before graph feasibility; the graph does not replace these. The code's original whole-only cycle detector remains redundant with the graph for valid shaped inputs but provides historical diagnostics; removing it merely to save lines would change existing error behavior. The graph alone cannot establish all event admission/retry rules, exactly as the documentation warns. The following concrete findings narrow that remaining gap.

## 5. New material findings register

All precise V5 references below are to the frozen native file `research/release_candidate_v5.py` (878 lines), abbreviated V5. "Demonstrated" means executed in this review; source-derived consequences are labeled. The severities concern persistent-state integrity or the specifically proposed preview boundary. Not every integration limitation blocks a Python-only preview.

| ID | Severity | Finding | Disposition |
|---|---|---|---|
| C2-001 | High | Ordinary duplicate delivery accepted on restore despite idempotency | Close before persistent preview |
| C2-002 | High | Local equivalent witness can accept impossible same-source delivery | Close before persistent preview |
| C2-003 | High | Counter/ID gap acceptance and millionth-ID restore failure | Fix or enforce explicit cap before preview |
| C2-004 | Medium | Non-plain Mapping accepted but cannot serialize | Define plain JSON input or normalize/reject |
| C2-005 | High (integration) | ReferenceBridge restore hard-wired to old reader | Must fix before using bridge with V5 |
| C2-006 | High (integration) | Bridge convenience read aliases nested authoritative data | Must detach before in-process integration |
| C2-007 | Medium (integration) | Multi-report convenience command may partially commit then fail | Define atomic or partial-disposition API |
| C2-008 | Medium | Host cache mutable alias/stale bypass | Keep private/optional; guard before use |
| C2-009 | Medium | Legacy normalization/rollback and release packaging not operationally closed | Explicit preview scope/backup flow |
| C2-010 | Medium | Performance evidence excludes real frame and persistence workload budget | Agree bounded budgets, pilot; no broad rewrite |
| C2-011 | Medium (scope/diagnostics) | Restored envelope is decoded JSON, not raw parser/security guarantee | Document and enforce boundary in adapter |

### C2-001 — Ordinary exact delivery duplicates survive restore (HIGH, demonstrated)

V5:331-351 prevents duplicate ordinary reports using listener, source ID, typed payload, exact whole/field argument lists and equivalent_to=None. V5:126-148 checks duplicates only for non-null equivalent_to. V5:790-819 validates individual report links but never checks duplicate ordinary delivery classes.

Construct a legitimate small world, copy the sole report into a second report ID in a detached snapshot, append the ID to the same listener's index and increment its counter. All graph edges can be acyclic, all fields are valid.

```python
w = KnowledgeWorld()
w.fact("f", subject="s", predicate="p", value=1)
a = w.observe("a", "f", details={"x": 1})
r = w.report("a", "b", a)
s = w.snapshot()
from copy import deepcopy
s["records"]["rep_000002"] = deepcopy(s["records"][r])
s["actor_records"]["b"].append("rep_000002")
s["report_counter"] = 2
fresh = KnowledgeWorld.restore(s)
assert fresh.snapshot() == s
assert w.report("a", "b", a) == r
assert fresh.report("a", "b", a) == r
assert len(fresh.view("b", current_only=True).items) == 2
```

Observed: restores exact; both retry paths return rep_000001; two current records are exposed by the restored state. No valid public trace can append the duplicate under this ordinary report identity. This is not the deliberate independent-provenance feature (source ID is identical). It violates idempotency and fail-closed persistent state. The duplicate-equivalent rule already rejects the analogous case, so ordinary parity is appropriate.

Recommendation: validate uniqueness of ordinary delivery identity using the *same* typed equality and correction-list ordering semantics, before exposing the world. Include exact numeric-semantic match (1 vs 1.0) but preserve stored representation. Do not collapse independent source IDs or legitimate distinct correction requests. A per-listener/source grouping avoids all-world scans; decide whether to derive canonical typed fingerprints or compare only within candidate groups. Add negative fixture plus positive different-source, different-payload, different-correction tests. No silent deduplication of existing saves.

### C2-002 — Equivalent correction witness is necessary but insufficient (HIGH, demonstrated)

V5:126-148 verifies an earlier non-equivalent correction replacement with same fact/actor/payload and a field present in its payload; graph at :108-124 includes equivalence dependency. But runtime first runs exact delivery lookup (:558-564), then redundancy lookup (:566-584). If the only nonempty redundant request is exactly the earlier same-source correction, runtime must return the original ID, never append an equivalent record.

```python
w = KnowledgeWorld()
w.fact("f", subject="s", predicate="p", value=1)
a = w.observe("a", "f", details={"x": 2})
b = w.observe("b", "f", details={"x": 1})
r = w.report("a", "b", a, supersedes_fields={b:["x"]})
s = w.snapshot()
row = deepcopy(s["records"][r])
row.update(supersedes_fields={}, equivalent_to=r)
s["records"]["rep_000002"] = row
s["actor_records"]["b"].append("rep_000002")
s["report_counter"] = 2
fresh = KnowledgeWorld.restore(s)  # accepted
assert w.report("a","b",a,supersedes_fields={b:["x"]}) == r
assert fresh.report("a","b",a,supersedes_fields={b:["x"]}) == r
```

Observed: both retry calls return rep_000001. The new fabricated equivalent is unreachable, despite looking graph-feasible. There is one corrected pair and only one meaningful field request; it is already the identical ordinary correction. A plain report would create an ordinary row, not this marker. An actor-local witness alone fails to account for admission precedence.

This does not mean exact original redundant request history must be stored. The owner's declared state identity permits subset collapse. It means the earlier replacement must have at least one *possible* redundant request that would create the claimed equivalence class after exact retry resolution. For a same-source target whose entire correction is one field and no whole edges, that is impossible. With multiple corrected pairs a proper subset can make it possible; with different sources the exact-match collision need not occur. Test positive controls and do not broadly forbid same-source equivalence. Formalize this narrow existence condition, or conservatively explicitly restrict it as part of a versioned contract; do not create an event audit log just to fix this. The original IR-007 fabricated unrelated ordinary target is fixed; this is a different, more subtle admission gap.

### C2-003 — ID namespace continuity and legitimate session ceiling (HIGH)

V5:299-313 and :586-600 create IDs with minimum six digits via :06d. V5:762-770 restores only exactly six decimal digits via r"obs_(\d{6})"/r"rep_(\d{6})"; :870-873 validates counter against maximum, not contiguous canonical ID set. Graph orders by numeric suffix, not exact ID allocation sequence. Source-derived: the first millionth observation/report creates a seven-digit ID and cannot restore. No million-record allocation required to demonstrate the boundary.

```python
w = KnowledgeWorld()
w.fact("f", subject="s", predicate="p", value=1)
r = w.observe("a", "f", details={"x":1})
s = w.snapshot()
s["records"]["obs_999999"] = s["records"].pop(r)
s["actor_records"]["a"] = ["obs_999999"]
s["obs_counter"] = 999999
fresh = KnowledgeWorld.restore(s)  # accepted gap
assert fresh.observe("a","f",details={"x":2}) == "obs_1000000"
KnowledgeWorld.restore(fresh.snapshot())  # KnowledgeError
```

Executed exactly this near-boundary synthetic accepted snapshot: restored gap, successful append obs_1000000, then rejection "record id does not match record kind." This is both acceptance of unreachable numbering (no deleting public operation) and a direct accepted-state continuation defect. The legitimate millionth-entry failure is a source deduction, not a million-entry benchmark. Report IDs have the same format and counter logic. A long-session profile of only 10,600 records cannot establish lifetime safety.

Recommended bounded disposition: accept canonical decimal IDs with the actual formatter (minimum six digits, ASCII only, positive, exact suffix), enforce contiguous per-kind sequence or explicitly define omissions if future pruning is ever supported. Alternatively impose an explicit preview cap well below the limit and reject before incrementing on both ingestion and restore. Do not silently roll over, reuse IDs, or prune history. Include zero, gap, Unicode decimal spelling, 999999 and 1000000 boundary tests for both kinds. No large allocation is necessary for unit testing the allocator boundary. This is inherited from the baseline but remains relevant to the preview contract.

### C2-004 — Python mapping input contract wider than JSON encoder (MEDIUM)

V5:172-199 recursively accepts Mapping, converts only the outer details map, and deepcopies nested values. Python collections.UserDict is an ordinary Mapping but not directly JSON serializable. The public call below succeeds, and json.dumps(w.snapshot(), allow_nan=False) raises TypeError.

```python
from collections import UserDict
w = KnowledgeWorld()
w.fact("f",subject="s",predicate="p",value=1)
w.observe("a","f",details={"x":UserDict({"nested":1})})
json.dumps(w.snapshot(),allow_nan=False)
```

Observed TypeError "Object of type UserDict is not JSON serializable." This is outside the declared finite decoded-JSON model, not evidence that plain dict/list payloads fail. But the public API accepts Mapping and promises strict JSON persistence. The native comparator also explicitly tests UserDict. Define the preview input domain as decoded built-in JSON values, checking/rejecting unsupported nested mapping classes or consistently normalizing to detached dicts and lists on ingestion. Keep raw request types and bounds in docs. Recursive/cyclic Python objects and extreme nesting are excluded from the experimental model; no claim of hostile-object safety. Resource limits can be bounded by an adapter, not an elaborate new core feature.

### C2-005 — V5 is not actually integrated with ReferenceBridge restore (HIGH, integration only)

integration/reference_bridge.py:12, 26-29 and 190-193 imports the protected KnowledgeWorld and uses its class directly on restore even when a V5 instance is supplied as world. Executed:
```python
from integration.reference_bridge import ReferenceBridge, response_for
b = ReferenceBridge(w)  # w is native V5
response_for(b, {"op":"restore","snapshot":w.snapshot()})
```
Result ok=false, unsupported snapshot version. Passing a compatible snapshot with version changed to 4 in disposable test instead succeeded and replaced b.world with protected core of version 4. Do not use that relabel operation as migration. Thus an injected V5 world can silently switch implementations on compatible V4 input. The actual protected bridge has never been promoted to V5; this is a barrier to existing-bridge integration, not an unexpected regression of static V5 direct use. Bind the backend class/factory including its exception type consistently, and test native V5 save/reload, legacy migration and continuation through the actual bridge. Exclude the bridge from a direct Python-only preview until qualified.

### C2-006 — Convenience read mutates historical authoritative state (HIGH, integration only)

integration/reference_bridge.py:49-86,153-160 builds a new outer details dict but references nested values from world._records. Direct in-process dispatch exposes that nested alias:
```python
r = w.observe("a","f",details={"x":{"nested":1}})
b = ReferenceBridge(w)
result = b.dispatch({"op":"records_for_fact","actor":"a","fact_id":"f"})
result["records"][0]["details"]["x"]["nested"] = 99
assert w.snapshot()["records"][r]["details"]["x"]["nested"] == 99
```
Executed: nested value became 99. The JSON transport serializes a copy across process boundaries; this witness is in-process, not a claim of remote direct mutation. Same result shape in report_current_fact may return aliases. Does not occur with core.view() or snapshot() (deep copies). Constitution requires no silent history mutation. Deep-copy/detach the boundary or use a dedicated host-only detached core projection; test nested list/object mutation. Prefer a small defensive adapter fix over exposing private core structures to a new native port.

### C2-007 — Batch report_current_fact partial rejection (MEDIUM, integration)

integration/reference_bridge.py:163-187 iterates reports separately. An actor A has an independent observation then a report originating from C. Sending all current fragments to C succeeds for the first, then the second violates provenance-cycle rules. I executed:
```python
w = KnowledgeWorld()
w.fact("f",subject="s",predicate="p",value=1)
a = w.observe("a","f",details={"x":1})
c = w.observe("c","f",details={"x":2})
w.report("c","a",c)
result = response_for(ReferenceBridge(w), {
 "op":"report_current_fact","speaker":"a","listener":"c","fact_id":"f"
})
```
Observed ok=false, "report would create a provenance cycle"; report_counter advanced 1 to 2. Each individual core transition is valid; the convenience command is not atomic. Do not call this a core rejection-atomicity failure. Define explicit batch semantics (transactional preflight, or per-delivery statuses and documented partial success). In pilot, use exact low-level report until decided.

### C2-008 — Optional cache boundary (MEDIUM, demonstrated conditional misuse)

research/operational_bottleneck.py:38-46 exposes the original view.items (tuple of mutable dictionaries), :56-65 exposes world/cache, :66-94 invalidates successful writes by destination, :95-115 caches and restores with empty cache. Under frozen read-only exclusive owner workloads it works. Executed mutation of a returned cached view's nested details: next cached query saw 99, actual core still 1. Executed adapter-mediated observe: both cached and direct views rebuilt to 2 records. Then direct w.world.observe bypass: cached view stayed 2, core had 3. These are violations of the adapter's stated constraints, not defects under those constraints. Do not make this cache public as-is, or treat frozen dataclass as deep immutability. Keep private read-only coalescing for one owner, one view shape (the adapter only accepts current_only flag); return immutable projections or detached copies if sharing, and ensure all writes route through a single owning boundary. Thread safety not established. Two entries is not a memory budget: archived dispatcher cached up to 902 items. Previously returned views are snapshots, not live views; that normal property is not a bug.

### C2-009 — Compatibility and packaging (MEDIUM for bounded preview, HIGH if promising historical support)

V5:657-712 normalizes old saves, preserving prior V1-V3 erasures; version 5 cannot be read by actual release. I generated actual tagged-release field-then-whole and boolean-to-number report states: both rejected as intended, with distinct errors. In a real release-generated one-record backup, upgrade succeeded, added a second record, old reader rejected V5; restoring original backup recovered one record, losing the later update. This confirms the stated trade-off, not a migration tool.

The bundle contains no authentic pre-v0.0.12 producing implementations. Synthetic legacy projections cannot establish their schema truth. Version labels do not authenticate format. In particular V5:700-707 unconditionally erases supersedes for V1 and field/equivalence relations for V1-V3; this is documented prior normalization, not verified preservation of genuine historic data. For a preview, support fresh V5 worlds and explicitly screened V4 copies only, mark V1-V3 unqualified/unsupported for operational migration unless authentic fixtures become available. Avoid importing relabeled modern saves with nonempty fields that would be erased. Document an operator workflow: retain immutable original bytes and digest, inspect candidate restore in separate destination, never overwrite on rejection, record normalized version and compatibility diagnostics, have explicit forward-only or backup rollback semantics with user consent to loss of subsequent progress. Separate changes to package version/metadata from snapshot version. pyproject.toml:6-14 still packages only ghost_knowledge at 0.0.12, proprietary prototype evaluation license; native V5 is not installed by that package. Provide explicit preview distribution with correct imports/version/license/scope, not a misleading claim that the current package includes V5.

### C2-010 — Performance scope (MEDIUM, qualification condition)

Detailed evidence in section 7. No engineering need to impose a 1 ms target on every profile without an actual game requirement. Need developer-approved bounds, including max actor history/record count, payload size, save schedule, planned device and stall tolerance. Larger works can be handled with staged checkpointing by the host only if semantics and persistence are qualified. Do not claim commercial or engine performance from Python telemetry. No blanket caching or pruning.

### C2-011 — Raw boundary and diagnostic ordering (MEDIUM, declared scope)

V5:657-667 invokes historical _restore_native first and conditionally translates KeyError/TypeError/AttributeError when shape_issues finds malformed structure; normalized shape/graph/witness checks then run. This is deliberately not a strict preflight that replaces every diagnostic. The native test injects KeyError on an otherwise valid envelope and expects propagation. My missing ancestor/list/missing-key permutations returned controlled KnowledgeError across six record insert orders each. This is good within ordinary decoded JSON. Exact error *message* need not be stable for multi-defect inputs, and this scheme may traverse before shape check on malformed data. No universal arbitrary-object exception guarantee, no denial-of-service bound or raw JSON duplicate-key check. The HTTP bridge uses json.loads directly (integration/http_bridge.py:9-20); JSON decoding semantics need a documented policy if engine transport consumes external files. Do not expose unauthenticated host truth/snapshot over an untrusted network; current loopback development transport and ThreadingHTTPServer are not a thread-safe game server. Prefer a single-owner bounded command path, explicit schema/version validation and quotas at the integration boundary. No security certification attempted.

## 6. Correctness and architecture adjudication

### 6.1 Restrict-first as a product decision

The owner direction in docs/FINAL_CONTRACT_ADJUDICATION_V1.md selects restrict-first prospectively; this resolves Cycle 1's main policy ambiguity. A partially superseded record cannot later be wholly superseded: the host must explicitly compose permitted corrections. A whole correction of another current replacement remains possible unless that replacement independently has partial outgoing replacements. The constitution favors explicit, actor-local correction rather than inferred lineage-wide rewriting. This decision is simple, coherent and does not require Align as a default. Preserve align as research, not a hidden fallback when a save fails.

I independently confirmed field-then-whole atomic rejection, same-event overlap rejection, forward-target, mixed and partial cycles, actor order vs same-kind ID order. Valid controls passed the 49 independent grid cases. In original malformed provenance, 6/6 permutations each reject missing indirect source, list ancestor and missing ancestor key. The source traversal check does not indiscriminately catch all exceptions. Internal malformed state outside public API is not a guarantee about arbitrary memory corruption. These are bounded assurances.

The source-specific report payload comparison reads the speaker's *historical* record details. A current-only view filters superseded records; the host can explicitly decide to report previously acquired information. This is the existing explicit source-ID design, not automatically a leakage defect. The host-facing convenience operation may choose current-only content. Do not change that behavior silently to infer beliefs or force global truth.

### 6.2 Typed JSON and retry identity

The chosen semantic equality distinguishes true from numeric 1, false from 0, string from number, compares nested objects/lists, allows finite numeric representation equivalence (1 and 1.0; signed zero). The actual admitted stored representation remains intact. New tests exercised bool->number report rejection, view.has('x',1) false for bool, and 1.0 delivery retried as 1 returning same record ID while preserving 1.0. V5:11-40, :202-213, :224-230, :331-351, :460-527, :802-817 apply the typed comparisons. A Python bool is a subclass of int; the exact type first dispatch avoids the previous conflation. The separate 768-coordinate payload checks reproduced. API has(key,None) remains key-presence by explicit policy, not exact null search. Numeric equivalence in Python does not define C# integer range, precision, decimal coercion or JSON parser semantics. Cross-language fixtures should include nested arrays/objects, null, 2^53 +/- 1, negative zero, explicit float/integer representation, and nonfinite rejection. The nested Mapping limitation is C2-004.

The native equivalent delivery test proves plain and redundant corrections can appear in either order and obtain distinct IDs; subsets of the same correction witness share one ID as intended by the documented state-identity contract. It rejects duplicate equivalent classes. C2-001/002 do not invalidate that choice. They demonstrate that restore must enforce the identity rules it claims to represent. The original exact-request audit question is settled: no such audit is promised; if a later application requires a full request log, that is a separate host responsibility.

### 6.3 Static candidate maintainability

Independently counted AST metrics using the same decision-node definition as Cycle 1 (If, For, While, Try, BoolOp, comprehension):

| File | Lines | AST statements | Decision nodes |
|---|---:|---:|---:|
| Protected core | 696 | 483 | 181 |
| Static V5 | 878 | 637 | 274 |
| Change | +182 (+26.1%) | +154 (+31.9%) | +93 (+51.4%) |

This is not trivial growth, but it adds concrete requirements: typed recursive comparison, structural shape, graph feasibility, normalization, semantic witnesses. It is standalone stdlib-only (copy, dataclasses, math, re, typing, graphlib; future annotations); no dynamic source generation or research dependency needed at runtime. Private graph helpers and terse comprehensions at V5:106-124 favor concise research code over readability. A small formatting/refactoring pass may be appropriate when merging but not a mandatory new framework. Do not confuse AST count with cyclomatic complexity, memory, performance or value. The old function-level attribution did not cap candidate cost. Core's graph builds several sets, sorts edges and ID sequences and adds an acyclicity traversal, so it costs restore time and memory; the old whole-supersession and provenance chain traversals can still be quadratic on long chains. No observed runaway ordinary-workload behavior; long chain/extreme histories not benchmarked here. For preview, set explicit representative budgets and measure only relevant paths (including duplicate-group validation after C2-001/002). Retain diagnostic-specific tests.

## 7. Operational and hotspot assessment

### 7.1 Frozen workload design

research/operational_gameplay.py:22-31 declares profiles and illustrative reference values. :82-122 initializes one fact, one observation per NPC, checkpoint (copy, exact JSON encode/decode and restore) then verifies exact state/counters. :132-193 runs deterministic scripted incidents and queries, excludes checkpoint time from emulated frame counters. Each incident has 2 observations (one correction), 2 report appends, 1 exact retry, 2 additional views; alternating whole/partial corrections, relay unchanged by later local correction. Scheduled queries test initial knowledge and host-secret absence, latest expected local information and hash full view items. Checkpoints replace world with restored instance; subsequent frames continue. One can trust these shared-policy semantic checks, not infer effects of every accepted operation or a complete game.

| Profile | NPCs | Frames | Scheduled queries/frame | Incidents/frame | Checkpoint interval |
|---|---:|---:|---:|---:|---:|
| distributed_100 | 100 | 120 | 1 | 1 | 60 |
| distributed_1000 | 1,000 | 120 | 10 | 1 | 60 |
| distributed_10000 | 10,000 | 60 | 100 | 10 | 30 |
| long_session_1000 | 1,000 | 600 | 10 | 4 | 150 |
| dispatch_hotspot_1000 | 1,000 | 180 | 3 | 2 | 60 |

Two timing repeats in reversed order and separate traced memory pass for primary implementations; actual historical release single reference pass. The five profiles reuse one fact and small payloads; not independently sampled NPC behaviors or an engine loop. No disk I/O, network, rendering, garbage-collection control beyond between runs, actual wall-clock session, conflict branching or complex equivalent delivery in this operational path. Actor-local history concentration, not population alone, controls view cost. The checkpoint verification/hash outside timings is substantial harness work; save/restore timing does include JSON encoding/decoding, excludes disk and verification. The "whole 60 Hz frame" screen is only the summed Ghost-call time compared to 16.667 ms, not full engine frame. Memory tracing includes harness/retained samples/snapshots, not engine-only RSS.

### 7.2 Preserved timing data — original environment, not remeasured medians

Data from committed research/operational_gameplay_qualification_v1_result.json; p95 nearest rank, milliseconds. Each row includes direct core-summed p95, V5 wall p95 and V5 in-memory save/restore p95.

| Profile | Protected core | Historical release | Native V5 | V5 wall | V5 save | V5 restore |
|---|---:|---:|---:|---:|---:|---:|
| distributed_100 | 0.112 | 1.506 | 0.115 | 0.144 | 6.538 | 14.744 |
| distributed_1000 | 0.122 | 7.322 | 0.134 | 0.231 | 16.288 | 37.524 |
| distributed_10000 | 1.142 | 652.659 | 1.280 | 2.165 | 163.040 | 329.337 |
| long_session_1000 | 0.864 | 140.922 | 0.913 | 1.244 | 143.245 | 355.569 |
| dispatch_hotspot_1000 | 11.260 | 22.689 | 11.401 | 14.469 | 30.876 | 67.641 |

All native p95 core frames below 16.667 ms. 10k and dispatcher miss illustrative 1 ms p95; 10k and long session miss 100 ms save/restore. V5 above-1-ms counts respectively 0, 0, 120, 5, 332 across the two timing passes; no V5 frame over 16.667 ms in that evidence. These are not formal performance gates. Note particularly the relative restore cost at 10k and long histories; some of that overhead buys stronger validation. Historical release's global scans explain much of the difference, not a claim of hundreds-fold V5 integrity improvement.

| Profile | Final records | JSON bytes | Traced live (bytes) | Traced cumulative peak (bytes) |
|---|---:|---:|---:|---:|
| distributed_100 | 580 | 147,543 | 819,052 | 3,149,284 |
| distributed_1000 | 1,480 | 356,344 | 1,918,243 | 7,778,611 |
| distributed_10000 | 12,400 | 2,951,826 | 14,243,067 | 63,022,649 |
| long_session_1000 | 10,600 | 2,729,025 | 12,984,737 | 56,926,970 |
| dispatch_hotspot_1000 | 2,440 | 605,584 | 3,772,235 | 13,414,708 |

Memory last after-restart sample; peak is cumulative traced allocation, not steady memory use. No extrapolation to hours of play. No pruning; history grows deliberately.

### 7.3 Hotspot attribution

From committed research/operational_bottleneck_attribution_v1_result.json, original two timing repeats. The instrumentation measures per-call duration; samples include timer/wrapper overhead and categorization depends on the frozen call pattern (not universal inference of retries/relays). In Probe.call :18-22, each measurement stops before appending to timing list. The wrapper frame includes wrapper overhead, invalidation, eviction, allocation, cache bookkeeping. On a hit, "view_reuse" measures OrderedDict.pop alone; attribution shares are summed measured per-call time, not percentages of full engine wall time.

| Profile | V5 direct p95 ms | Coalesced p95 ms | Direct wall ms | Coalesced wall ms | Direct view builds | Avoided |
|---|---:|---:|---:|---:|---:|---:|
| distributed_100 | 0.130 | 0.135 | 0.166 | 0.169 | 720 | 6 |
| distributed_1000 | 0.176 | 0.200 | 0.275 | 0.297 | 2,880 | 0 |
| distributed_10000 | 1.695 | 1.878 | 2.614 | 2.789 | 14,400 | 0 |
| long_session_1000 | 0.998 | 1.032 | 1.338 | 1.364 | 21,600 | 4 |
| dispatch_hotspot_1000 | 11.761 | 6.897 | 14.891 | 9.836 | 2,520 | 1,080 |

Direct runtime share of view_build: 36.83%, 41.40%, 39.86%, 54.73%, 86.53% respectively. Direct and coalesced has counts: 960, 5,280, 26,400, 33,600, 3,600 respectively, unchanged. Independently derive view counts with 2 repeats x frames x (queries + 2*incidents): 720, 2,880, 14,400, 21,600, 2,520. For dispatcher, 1,080 avoided is 42.86% of builds; p95 frame ratio 0.5865 (-41.35%), wall ratio 0.6605 (-33.95%). Direct-over-plain p95 ratios respectively 1.084, 1.326, 1.353, 1.052, 1.017. This confirms instrumentation overhead varies and matters. Plain reference is contextual one run, not a statistically matched winner. Four distributed/long profiles see 3.5-13.5% higher wrapper p95 under cache; not a global improvement. Optional adapter is a reasonable research conclusion.

### 7.4 Independent one-pass reproduction

I executed the original frozen workload via measured_run on protected direct, native V5 direct and V5 coalesced, one fresh timing pass per profile/mode (15 runs, alternating order between profiles, GC collection before each, not simultaneous with regression). For each, compared the full semantic object against the committed operational result (trace hash AND checkpoint digests and counts): all exact. Did not rerun the historical release timings or repeat traced memory passes. Original measurement timing results remain preserved; local single pass is corroboration, not a statistically definitive speed comparison.

| Profile | Mode | Frame p95 ms | Wall p95 ms | View builds | View share % | Save p95 ms | Restore p95 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| distributed_100 | Protected | 0.114 | 0.136 | 360 | 36.43 | 4.878 | 10.327 |
| distributed_100 | V5 | 0.111 | 0.133 | 360 | 36.76 | 4.766 | 11.388 |
| distributed_100 | Cache | 0.115 | 0.142 | 357 | 36.94 | 5.171 | 12.185 |
| distributed_1000 | Protected | 0.126 | 0.197 | 1,440 | 43.09 | 11.860 | 17.623 |
| distributed_1000 | V5 | 0.136 | 0.197 | 1,440 | 40.91 | 16.598 | 26.773 |
| distributed_1000 | Cache | 0.149 | 0.207 | 1,440 | 39.59 | 11.912 | 28.103 |
| distributed_10000 | Protected | 1.202 | 1.765 | 7,200 | 44.93 | 132.569 | 207.309 |
| distributed_10000 | V5 | 1.307 | 1.902 | 7,200 | 42.24 | 119.131 | 313.764 |
| distributed_10000 | Cache | 1.502 | 2.068 | 7,200 | 42.46 | 147.656 | 353.896 |
| long_session_1000 | Protected | 0.756 | 0.994 | 10,800 | 61.43 | 131.118 | 170.867 |
| long_session_1000 | V5 | 0.752 | 0.989 | 10,800 | 56.52 | 134.338 | 312.566 |
| long_session_1000 | Cache | 0.917 | 1.147 | 10,798 | 55.35 | 132.502 | 332.627 |
| dispatch_hotspot_1000 | Protected | 8.522 | 10.635 | 1,260 | 86.84 | 23.856 | 36.207 |
| dispatch_hotspot_1000 | V5 | 8.737 | 10.921 | 1,260 | 86.41 | 23.307 | 49.591 |
| dispatch_hotspot_1000 | Cache | 5.280 | 7.246 | 720 | 75.56 | 27.347 | 85.678 |

The dispatcher avoided 540 builds in one repeat and reduced p95 about 40% locally. The directional result agrees with the archived two-repeat experiment. At 10k and long-session scale, restore remains costly. Sample counts of time-series frames are autocorrelated, and the size of the concentrated actor history grows; p95 is a useful empirical workload statistic, not a confidence interval across independent devices. Raw data are retained in the review verification archive. I find no fabricated speed claim in the team's cautious wording. The risk would arise if these results are presented as an actual Unity frame rate, an SLA, or proof that every NPC can query every frame.

## 8. Compatibility boundaries and release workflow

Explicitly reject invalid old state; distinguish typed invalidity from schema support. The preserved 13 scenario migration matrix is useful because the old implementation actually emits those examples, unlike relabeled v1-v3. But 12/13 does not mean 92% of customer saves upgrade. There is no representative customer corpus. Save rollback must be an operator-level workflow, not an accidental old restore call. A preview should not encourage importing precious saves; fresh test worlds and copy-only screened V4 migration are enough. Document migration conditions and no reverse converter. Authentic v1-v3 support may remain excluded rather than blocking an otherwise qualified fresh preview indefinitely.

A safe preview checklist must include versioned, separately identified package, actual import entry point for native V5, documentation of input and save schema, license/evaluation terms, single-owner assumption, finite resource bounds and compatibility errors. Offer a minimal working example that exercises correction, relay, independent copies and exact save/reload. The original PRODUCT_CONTRACT remains important; owner should record version-specific refinements without silently weakening original fail-closed claims. No version or marketing statement is approved in this review.

## 9. Research-to-gameplay and commercial integration

The product is an explicit per-actor knowledge ownership layer, not an AI decision-maker. The constitution draws the right boundary: the host owns perception, communication decisions, movement, behavior and narrative; core only exposes state. Keep that boundary. Static V5 is usable independently of its research scripts; no server, LLM or simulation subsystem is needed. Research tools and old candidate builders belong outside distribution.

The Python ReferenceBridge and Unity prototype are valuable reference interfaces, not an integration-ready V5 package. The bridge currently consults private record/fact fields for convenience, exposes mutable aliases and binds restore to protected core; C2-005/006/007 must be addressed before promising that path. The existing Unity client (integration/unity/com.ghocentric.ghost-knowledge-core/Runtime/GhostKnowledgeClient.cs:19-105) maps fact, observe, report-current-fact, records-for-fact and view; no complete native V5 correction, identity or persistence contract there. A C# port should use language-neutral fixtures, not assume Python equality, dict identity or graphlib behavior translates automatically. No Unity compile, Unreal build, device/run integration, frame/RSS measurement or C# parity was performed in this review. Public HTTP should not be shipped as the game's unrestricted transport; serialize command ownership.

The existing docs/RESEARCH_TO_GAMEPLAY_ROADMAP.md proposes a strong comparative witness scenario. I support it with finite acceptance criteria:

1. Prototype a small stealth/witness interception scenario: independent conflicting accounts, restricted reported fields, interrupted communication, explicit actor-local correction, save/reload mid-relay, reaction driven by host.
2. Develop a credible conventional host-state comparator with equivalent visible behavior, content and acceptance tests. Do not handicap the comparator with unnecessary complexity. Track changed host code, test count, developer time, failure rate, run-time cost and integration friction. Do not use structural metric ratios as a commercial-value proxy.
3. Use replayable language-neutral event fixtures and expected snapshots/views/return IDs, including all new C2 witnesses as negative fixtures. Qualify the backend class and detached read ownership before cross-language integration.
4. Establish preview operating limit on target hardware and measured end-to-end save/load (actual disk/transport if required). Initially run small numbers of NPCs and route reports through the engine's own scheduling. Optional read coalescing only for measured concentrated cases and only with exclusive ownership.
5. Expand only when measurable developer or player value warrants it. No market willingness-to-pay claim follows from this archive. Pilot feedback and successful implementation comparison, not more generic coverage, determine subsequent commercial investment.

## 10. Reproducibility and audit trail

### Executed commands (disposable only)

Use a new directory; the included historical shell runners are evidence, not safe release/test entry points. They can commit/push. The commands below were run on a disposable clone with installed pytest and coverage. Local version details in section 2. Original paths in archived scripts/logs refer to the phone and should not be used.

```sh
git clone -b main history/Ghost-Knowledge-Core.bundle disposable-gkc
cd disposable-gkc
git bundle verify ../history/Ghost-Knowledge-Core.bundle
git fsck --full
git rev-parse HEAD
git status --short
python -m pytest -q -p no:cacheprovider tests
python -m research.release_contract_finalization_experiment \
  /tmp/new-run/result.json ../historical/v0.0.12_core.py
python -m research.oracle_integrity_experiment \
  /tmp/new-oracle/result.json /tmp/new-oracle
```

Create output directories first. Candidate suite scripts are archived under evidence/*/candidate_suite.py. The targeted and reconciled scripts generate isolated candidate source in EVIDENCE, inject the class/error/view into ghost_knowledge and ghost_knowledge.core in that process, run the unchanged 13 direct test files. For finalization, run the archived release_contract_finalization_v1 candidate_suite.py with v4 and v5 mode; use a new EVIDENCE directory, never the archived directory.

```sh
export PYTHONDONTWRITEBYTECODE=1
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export EVIDENCE=/tmp/new-coverage
mkdir -p "$EVIDENCE"
export COVERAGE_FILE="$EVIDENCE/.coverage"
python -m coverage run --branch --source=research.release_candidate_v5 \
  -m pytest -q -p no:cacheprovider tests/test_release_contract_v5.py
python -m coverage run --append --branch \
  --source=research.release_candidate_v5 /path/to/candidate_suite.py v4
# Exactly three expected old literal-version failures, not general permission to fail.
python -m coverage run --append --branch \
  --source=research.release_candidate_v5 /path/to/candidate_suite.py v5
python -m coverage run --append --branch \
  --source=research.release_candidate_v5 \
  -m research.release_contract_finalization_experiment \
  "$EVIDENCE/result.json" ../historical/v0.0.12_core.py
python -m coverage json -o "$EVIDENCE/coverage.json"
python -m coverage report
```

The verification bundle accompanying this report contains the independently authored probes and operational replay script, compact exact outputs, candidate regression XML/logs, coverage, raw operational timing data and reproduced finalization/oracle summaries. Reproduction instructions identify the frozen source and temporary output locations. The full standalone report includes the new actionable counterexamples in section 5, the original-finding disposition in section 4 and the underlying data tables for every operational comparison. The ZIP is convenience evidence, not a script to apply to the repository.

### What was not verified

I did not authenticate the outer digest to a separate trusted exporter printout, access remote GitHub, run the original scripts' repository-mutating stages, rerun every original experiment independently, rerun historical mobile latency or traced-memory passes, certify arbitrary untrusted Python objects, test all possible reachable states, execute million-record workloads, validate genuine pre-v0.0.12 schemas, build Unity/C#, validate Unreal, test a shipping game or assess customer demand. Earlier ledger gap at 26b4873 remains. The frozen specification and runner reproduction are strong but share the team's expected labels; independent four-record and direct counterexamples supplement rather than replace them. No independent statistical population inference. Graph feasibility and 100% coverage are not proof.

## 11. Preview readiness checklist, stopping condition and verdict

### Required closure before bounded developer preview

| Gate | Current status | Minimum closure |
|---|---|---|
| Integrity and lineage | Pass | Preserve archive, hashes, prior findings |
| Targeted restrict, chronology, typed rules | Pass within bounds | Retain unchanged tests and expected native-version differences |
| Ordinary duplicate restore (C2-001) | Blocked | Reject duplicate classes; positive identity controls |
| Impossible same-source equivalence (C2-002) | Blocked | Prove/verify existence under chosen retry priority; narrow witness, no full audit log |
| Counter continuation (C2-003) | Blocked | Canonical IDs and continuation bound, or enforced explicit cap |
| JSON payload scope (C2-004/011) | Pending | Plain decoded JSON domain enforced; document mapping/raw boundary and resource limits |
| Migration/rollback (C2-009) | Pending | Fresh preview + screened copy-only V4; preserve original bytes, reject incompatible, no unqualified V1-V3 promise |
| Packaging and example | Pending | Correct preview version/import/license and sandboxed example |
| Affected-path cost/bounds (C2-010) | Pending | Agree actual pilot limits; measure one representative target-device pilot |
| Bridge/C# path (C2-005/006/007/008) | Not necessary for direct Python preview; blocked for promised adapter integration | Bind reader to backend, detach nested state, decide batch outcome, no public cache |
| Production authorization | Not granted | Separate explicit owner decision after corrective evidence |

This list intentionally prevents an open-ended review. Make the targeted implementation and tests for C2-001, C2-002 and C2-003 the closing correctness gate. Resolve C2-004 by defining/enforcing the supported input domain. Use the existing code, no broad refactor. Preserve the independent original failures, run original regression plus new assertions under coverage, and replay the bounded semantic and operational suite. A reviewer should check that all new witness results and unchanged valid controls agree, that no old save silently loses state, and that the pilot resource limits are explicit. If these conditions pass, remaining research questions (full history reachability, exotic Python values, genuine ancient schema support, larger-scale optimization, C# port) can be scoped out of the developer preview rather than keeping the entire product in indefinite research.

### Final independent release-readiness verdict

**HOLD current native V5 for a bounded, finite corrective qualification; not reject the architecture.** It would be premature to give external developers a persistence reliability promise with demonstrated unreachable ordinary/equivalent delivery states and the accepted-state ID continuation defect. It is sufficiently concrete and well tested for internal disposable gameplay exploration now. The next external candidate can be a deliberately bounded direct Python developer preview, not commercial production integration, if the gates above close and the owner explicitly authorizes distribution.

Commercial integration remains a different proposition: actual native adapter parity, save/version contract, workload budget, engineering usability, and visible gameplay advantage. The work has now reached a phase where a carefully scoped empirical product pilot is more informative than another unrestricted hardening campaign. Cycle 2 closed most Cycle 1 defects within declared bounds; its demonstrated remaining issues are specific and tractable. No new gameplay intelligence, world simulation, pruning policy, or unrelated architectural feature is justified by this review.

No changes to the repository or production promotion are authorized.

