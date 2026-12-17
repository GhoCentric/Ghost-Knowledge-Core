# Ghost Knowledge Core — Independent contract and engineering review

**Review cycle:** 1  
**Pinned repository checkpoint:** `0fbd954c7f191d2b86ec3b77843afb26df7faa7f`  
**Product version:** 0.0.12  
**Review classification:** Independent technical challenge, contract verification and adversarial testing  
**Production authorization:** None

## 1. Executive determination

**Verified — Evidence integrity and reproducibility**

The supplied source identities, historical complexity measurements and bounded experimental outcomes were independently reproduced.

**Qualified finding — F001 — Provenance repair**

The narrow missing-ancestor repair is technically justified and eligible for further independent qualification.

**Unresolved — F002 — Runtime restriction**

Resolves the demonstrated persistence inconsistency within the existing restore policy, but introduces an observable admission change and leaves compatibility questions unresolved.

**Blocked — F002 — Restore alignment**

Resolves the original witness but relies on insufficiently validated actor-index chronology.

The most consequential finding of this review is that **both F002 proposals address the originally identified inconsistency without establishing that the complete correction history accepted by restore could have been produced through legitimate public operations.**

I constructed and executed additional counterexamples demonstrating that all six implementations accept:

- Circular partial-field corrections.
- Circular correction histories combining whole-record and partial-field corrections.
- Corrections referencing records that appear later in the actor's acquisition history.
- Certain fabricated semantic-equivalence relationships that suppress independently delivered information.

These are inherited weaknesses, not regressions introduced by the proposed repairs. That distinction matters when deciding whether F001 should be qualified separately.

The experimental work is substantially more reproducible than a review of the summary alone would establish. Nevertheless, the zero-disagreement outcomes of the combined candidates must not be interpreted as complete contract conformance.

---

## 2. Scope and evidence actually inspected

The review uses the supplied `REVIEW_DOSSIER.txt` and the actual contents of `GKC_REVIEW_EVIDENCE.zip`, rather than relying on previous descriptions of the project.

The dossier establishes the product constitution as the controlling authority, the component contracts as research drafts, and both correction policies as unresolved hypotheses. I have retained that hierarchy throughout this review. [REVIEW_DOSSIER.txt, lines 1–7.]

### 2.1 Source and evidence inventory

| Material | Review performed |
|---|---|
| `PRODUCT_CONTRACT.txt` | Constitutional requirements and product boundaries |
| `docs/COMPONENT_CONTRACTS.md` | Component obligations and ambiguities |
| Formal Contract Stages 1–3 | Executable predicates, generators and expected outcomes |
| `ghost_knowledge/core.py` | Runtime operations, provenance, corrections, views and persistence |
| Six candidate implementations | Source identity, differences and execution |
| Six candidate diff files | Change scope and isolation |
| Hardening adjudication and forensics modules | Policy construction and experimental attribution |
| Qualification v3 runner | Historical replay, assertions, coverage and timing methodology |
| Residual complexity attribution | Structural metrics and historical reproducibility |
| Core and research tests | Selected regression execution and assertion inspection |
| Preserved result JSON files | Reported outcomes, witness evidence and limitations |
| Qualification logs, XML and coverage JSON | Integrity and recorded qualification totals |

### 2.2 Evidence integrity

| Verification | Result |
|---|---:|
| Archive manifest entries verified | 138 / 138 |
| Pinned Git blob hashes verified | 18 / 18 |
| Candidate sources reproduced | 6 / 6 |
| Qualification log hashes verified | 6 / 6 |

The archive contains 139 files, including its manifest. All 138 manifest-listed files matched their recorded SHA-256 digests and byte lengths. I also recalculated the 18 Git blob hashes from the supplied file bytes.

The standalone dossier is byte-for-byte identical to the archived dossier.

All six candidate source files were reproduced from the supplied baseline using the archived candidate-generation implementation.

**Limitation:** These checks establish internal consistency and content identity. They do not independently authenticate the complete Git commit tree or prove that the archived logs originated from the claimed execution environment.

No repository checkout, remote repository, release tag or production source was modified. Candidate tests were performed using isolated temporary copies.

---

## 3. Independent execution results

I distinguish four evidence classifications throughout this report:

| Classification | Meaning |
|---|---|
| **Demonstrated** | Independently executed and observed |
| **Source-derived** | Follows from inspected implementation |
| **Preserved** | Recorded in the supplied experimental evidence |
| **Unresolved** | Requires additional testing or a human contract decision |

### 3.1 Bounded experimental reproduction

I wrote a separate verification runner, loaded the six candidate implementations, and replayed the supplied executable specifications.

The resulting counts independently match the preserved qualification results.

| Candidate | Snapshot disagreements | Transition disagreements | Successful restores |
|---|---:|---:|---:|
| Baseline | 16 | 8 | 2,711 |
| F001 only | 0 | 8 | 2,711 |
| Restrict only | 16 | 0 | 2,719 |
| Align only | 16 | 0 | 2,719 |
| F001 + Restrict | 0 | 0 | 2,719 |
| F001 + Align | 0 | 0 | 2,719 |

Each candidate was evaluated against 5,526 snapshot cases and 2,719 public-transition steps across 273 traces.

**Reproduced contract disagreements** — Within the original bounded specifications only (underlying chart data).

| Candidate | Snapshot disagreements | Transition disagreements | Total |
|---|---:|---:|---:|
| Baseline | 16 | 8 | 24 |
| F001 only | 0 | 8 | 8 |
| Restrict only | 16 | 0 | 16 |
| Align only | 16 | 0 | 16 |
| Combined restrict | 0 | 0 | 0 |
| Combined align | 0 | 0 | 0 |

This represents 49,470 candidate-case or candidate-step evaluations. It does not represent 49,470 independent statistical trials; substantial portions of the traces share identical prefixes.

The align and restrict candidates also have different acceptance specifications. Consequently, their zero-disagreement outcomes cannot be interpreted as proof that the policies are equivalent.

### 3.2 Independent regression execution

I executed a selected cohort of 146 existing tests against each candidate, covering core operations, validation, snapshot restoration, provenance, correction ordering, downstream locality, fast paths, adversarial sequences, and relevant research specifications.

| Candidate | Independently executed tests | Result |
|---|---:|---|
| Baseline | 146 | Pass |
| F001 only | 146 | Pass |
| Restrict only | 146 | Pass |
| Align only | 146 | Pass |
| Combined restrict | 146 | Pass |
| Combined align | 146 | Pass |
| **Total** | **876** | **All passed** |

Each execution produced one runtime warning associated with the residual complexity attribution module's invocation path.

The preserved qualification XML independently confirms **352 passed tests for each candidate**, with zero recorded failures, errors or skips. The archived coverage reports show zero missing statements and branches.

I did not independently reproduce the complete 352-test cohort. The archive omits several dependencies, including `integration`, `demo` and `benchmark` implementations. Attempting full test collection produced six import-related collection errors.

This is a limitation of the supplied review package, not evidence that the complete repository's tests fail.

### 3.3 Historical complexity reproduction

This aspect of the original experimental methodology is particularly strong.

I independently reproduced the historical attribution result:

| Metric | Ghost | Flattened DIY |
|---|---:|---:|
| AST statements | 483 | 266 |
| Decision nodes | 181 | 100 |

The recomputed historical result has the exact recorded SHA-256:

`f4e7b7b1bb9697c80b5e7d409af395fc9264977b2d8e7323f2eb857378250520`

I also reconstructed the historical attribution test by reversing the explicitly documented live-test amendment. The reconstructed test produced the exact pinned Git blob hash:

`9879ff02829b8f95d3cecb85771ead676bd8a2e0`

Running that reconstructed historical test file yielded **8 passed tests**.

Thus, the historical constants were not merely preserved as documentation. The relevant historical source identities, exact output digest and original assertions were reproducible from the supplied materials.

I find no demonstrated evidence that the live attribution amendment improperly concealed the historical complexity measurements.

---

## 4. Findings register

Severity is assessed against the existing product constitution, not against an expectation that the software must support every conceivable feature.

- **Blocker:** Prevents qualification of a proposed policy as currently implemented.
- **High:** Demonstrated contract or state-integrity weakness.
- **Medium:** Material qualification, compatibility or methodological deficiency.
- **Low:** Engineering improvement that does not independently invalidate the repair.

Source line references below refer to the archived baseline `ghost_knowledge/core.py` unless otherwise specified.

| ID | Severity | Finding | Affected implementations |
|---|---|---|---|
| IR-001 | High | Missing indirect provenance ancestor causes uncontrolled exception | Baseline, candidates without F001 |
| IR-002 | High | Accepted field-then-whole correction creates unrestorable state | Baseline, F001 only |
| IR-003 | Blocker | Actor-index chronology is insufficiently validated | Align variants |
| IR-004 | High | Partial correction cycles are accepted | All six |
| IR-005 | High | Mixed whole/partial correction cycles are accepted | All six |
| IR-006 | High | Forward correction references are accepted | All six |
| IR-007 | High | Semantic-equivalence markers can fabricate correction history | All six |
| IR-008 | Medium | Equivalent-delivery identity can conflate distinct operations | All six |
| IR-009 | High | Malformed provenance can still cause uncontrolled exceptions | All six |
| IR-010 | Medium | Align snapshot oracle incorrectly labels same-event overlap | Align research specification |
| IR-011 | Medium | Coverage witness test does not assert every intended outcome | Qualification methodology |
| IR-012 | Medium | Matched timing workload does not exercise correction repairs | Qualification methodology |
| IR-013 | High | Existing-save compatibility and rollback remain unresolved | Both F002 policies |
| IR-014 | Medium | Structural attribution is not a complexity budget | All candidates |
| IR-015 | High | Python equality permits JSON payload type substitution | All six |
| IR-016 | Medium | Complete integration regression cannot be independently reproduced from archive | Evidence package |

These findings are examined individually below. Several share an underlying cause and should not automatically become separate development projects.

---

## 5. F001 — Missing indirect provenance ancestor

**Repair independently supported**

### IR-001 — Original defect

**Source:** `core.py:157–169`, `core.py:625–637`.

The original implementation traverses provenance using:

```python
record = self._records[current_id]
```

The traversal assumes every ancestor exists. Restore validates the immediate source but can encounter an absent indirect ancestor during traversal.

The proposed F001 repair adds:

```python
if current_id not in self._records:
    raise KnowledgeError("provenance references missing ancestor")
```

### Independent adjudication

| Requirement | Finding |
|---|---|
| Controlled rejection | Satisfied for the targeted missing-ancestor defect |
| Valid-state behavior | No observed regression |
| Historical record preservation | Unchanged |
| Public API | Unchanged |
| Snapshot format | Unchanged |
| Architectural boundaries | Preserved |
| External dependencies | None added |
| Structural cost | Two AST statements and one decision node |

All 16 uncontrolled missing-ancestor exceptions in the original bounded corpus were eliminated by F001.

The independent replay found no additional snapshot disagreement introduced by this patch.

### Engineering assessment

The repair is appropriately placed. It protects the actual dereference rather than catching `KeyError` around a large section of restore.

That distinction matters. A broad exception handler could conceal unrelated programming defects. The candidate instead identifies a specific invalid state and rejects it explicitly.

I found no compelling reason to replace this targeted repair with a larger architectural change.

### Recommended deterministic qualification witness

Construct:

```text
Report R2 (Actor C)
        |
        v
Report R1 (Actor B)
        |
        v
Missing ancestor (Invalid reference)
```

Expected: KnowledgeError, regardless of which report is encountered first during restore.

Repeat with different record-dictionary insertion orders, several provenance depths, existing valid ancestors, cyclic ancestors, and exact preservation of the input snapshot after rejection.

**F001 verdict: Eligible for further qualification independently of F002.**

This does not establish that all malformed provenance is handled correctly. IR-009 documents a separate weakness.

---

## 6. F002 — Correction admission versus persistence

### IR-002 — The underlying persistence defect

**Source:** `core.py:121–155`, `233–295`, `639–677`.

The baseline permits a whole-record correction of a previously partially superseded record. Restore subsequently rejects the resulting state.

This is a genuine contract defect regardless of which future correction policy is selected.

The controlling requirements are:

- `SNAPSHOT_RESTORE_MUST_PRESERVE_AUTHORITATIVE_STATE=YES`
- `SNAPSHOT_RESTORE_MUST_BE_EXACT=YES`
- `CORRECTIONS_MUST_BE_EXPLICIT=YES`

### Minimal independently executed witness

```python
w = KnowledgeWorld()

w.fact(
    "f",
    subject="s",
    predicate="p",
    value="host-truth",
)

old = w.observe(
    "a", "f",
    details={"x": 1, "y": 2},
)

partial = w.observe(
    "a", "f",
    details={"x": 2, "y": 2},
    supersedes_fields={old: ["x"]},
)

whole = w.observe(
    "a", "f",
    details={"x": 3, "y": 3},
    supersedes=[old],
)

restored = KnowledgeWorld.restore(w.snapshot())
```

```text
          Original record A
             x = 1, y = 2
             /          \
      Field x          Whole record
          /                \
   Correction B         Correction C
   First correction     Later correction

     Both corrections reference A
```

| Candidate | Outcome |
|---|---|
| Baseline | Accepts → restore fails |
| Restrict | Rejects atomically |
| Align | Accepts → restores |

Both proposed repairs resolve this particular witness.

That is established through execution, not merely inferred from their source.

### Evaluation of Policy A — Restrict

**Candidate source:** `candidates/restrict_only_core.py`, `_validate_supersedes`, approximately lines 276–297.

The repair reuses the already-computed field supersession index:

```python
if record_id in field_index:
    raise KnowledgeError(
        "cannot wholly supersede a partially superseded record"
    )
```

This is a narrowly scoped and inexpensive change.

It preserves the existing v4 restore acceptance profile for the particular whole/field overlap condition. It also uses the existing shared admission helper, meaning the restriction applies to both observations and reports.

I additionally tested an operation that wholly supersedes one partially corrected record while simultaneously correcting a field on another record.

Restrict rejected the entire operation, preserved the original snapshot and retained restorability.

**However, preserving the restore policy is not the same as preserving the entire public contract.** Applications that previously issued this operation successfully would now receive an exception.

The owner must explicitly decide whether that behavioral restriction is intended.

### Evaluation of Policy B — Align

**Candidate source:** `candidates/align_only_core.py`, `_validate_restored_state`, approximately lines 667–673.

The proposed repair compares the position of two replacement records in the actor's record list:

```python
order = self._actor_records[record["actor"]]

if order.index(replacement_id) >= order.index(
    superseded_by[old_id]
):
    raise KnowledgeError(
        "cannot partially supersede fully superseded record"
    )
```

For states generated through ordinary append-only public operations, the actor list provides a meaningful local acquisition order.

That makes the proposed policy reasonable enough to investigate.

The problem is not that actor-local order is intrinsically unsuitable. The problem is that restore validates membership and ownership without establishing all the ordering invariants necessary to rely on that list as authoritative acquisition history.

This leads to the first major new finding.

---

## 7. Newly demonstrated correction-history defects

### IR-003 — Actor-index chronology is not sufficient as implemented

**Blocker — Align**

**Source:** `core.py:539–555`; `candidates/align_only_core.py:669–673`.

Restore establishes that the actor index contains records with the correct owners and rejects duplicate membership. It does not establish that correction targets were acquired before their replacements.

I independently tested the same field-then-whole correction snapshot with three actor-index arrangements.

Let:

- A = original observation.
- B = partial correction of A.
- C = whole correction of A.

| Arrangement | Description | Outcome |
|---|---|---|
| A → B → C | Legitimate acquisition history | Accepted |
| A → C → B | Whole correction precedes partial correction | Rejected |
| B → C → A | Both corrections precede acquisition of their target | Accepted |

The third arrangement is impossible through ordinary public admission: the target must already exist before it can be superseded.

Nevertheless, both align candidates accepted it and returned an exact restored snapshot.

This demonstrates that the alignment rule validates the ordering of the partial and whole replacement records but neglects the ordering of the target itself.

**Actionable recommendation:** Before using actor order as a chronological contract, validate:

$$p(T)<p(R)$$

for every correction target $T$ and corresponding replacement $R$.

For the align policy's particular overlap condition, additionally require:

$$p(T)<p(P)<p(W)$$

where $P$ is a partial replacement and $W$ is the later whole replacement.

One position map per actor would permit these checks without repeatedly searching the same list.

This does not require timestamps, a distributed clock or an external event-history database. It requires validating the meaning already assigned to the existing record index.

---

### IR-004 — Circular partial-field corrections are accepted

**High — All implementations**

**Source:** `core.py:655–686`; `research/formal_contract_stage2.py:39–52`.

Restore detects whole-record supersession cycles. It rejects individual self-referencing partial corrections. It does not detect cycles composed entirely of partial-field edges.

I created two ordinary observations and then modified the detached snapshot:

```python
snapshot["records"][a]["supersedes_fields"] = {
    b: ["x"]
}

snapshot["records"][b]["supersedes_fields"] = {
    a: ["x"]
}
```

```text
Record A (Field x) -- A corrects B --> Record B (Field x)
Record A (Field x) <-- B corrects A -- Record B (Field x)
```

Observed: all six implementations accept this circular correction history.

Such a state cannot be constructed through a legitimate chronological sequence of these public operations.

Depending on the payload and fields involved, circular corrections can remove information from both current records without a causally valid replacement history.

**Requirement:** Corrections explicitly replace older information; history must remain causally explainable.

**Expected behavior:** Controlled rejection.

**Recommendation:** A validated backward-reference rule could eliminate this entire class of correction cycles without introducing an independent graph-cycle algorithm for every correction type.

---

### IR-005 — Mixed correction cycles are accepted

**High — All implementations**

**Source:** `core.py:639–686`.

I constructed a second witness:

```python
snapshot["records"][a]["supersedes"] = [b]

snapshot["records"][b]["supersedes_fields"] = {
    a: ["x"]
}
```

This differs from the preceding case because one edge is whole-record supersession and the other is partial supersession.

```text
Record A -- Whole correction --> Record B
Record A <-- Partial correction -- Record B
```

Observed: all six implementations accept this mixed correction cycle.

Neither proposed F002 repair prevents this state.

The whole-record cycle detector only follows `superseded_by`. The partial correction relation is not included in that traversal.

The credible-validator comparator also contains a whole-only cycle traversal at `research/credible_validator_benchmark.py:257–264`.

This means that agreement between Ghost and the credible validator is insufficient to establish correctness for this class of state.

**Recommendation:** Treat IR-004 and IR-005 as two witnesses for one chronology/integrity problem, rather than automatically implementing separate subsystems.

---

### IR-006 — Forward references to correction targets

**Severity:** High  
**Affected:** All six implementations  
**Source:** `core.py:639–677`.

A simpler counterexample requires no cycle and no whole/field overlap.

Create two observations, A and B, in that order. Modify A so that it supersedes B.

```python
snapshot["records"][a]["supersedes"] = [b]
```

Every implementation accepted the resulting snapshot.

The absence of cycles does not make this valid acquisition history. A correction cannot reference an older possessed record if that record was acquired afterward.

This is particularly relevant because enforcing older-target order would address this witness and the two preceding cycle witnesses together.

**Important qualification:** This is an inherited persistence-validation weakness. I do not attribute it to either F002 patch.

---

## 8. Equivalent delivery, retries and identity

### IR-007 — Fabricated semantic equivalence is accepted

**Severity:** High  
**Evidence:** Independently demonstrated  
**Source:** `core.py:608–621`, `455–458`, `316–360`.

Runtime creates equivalent deliveries under a narrow condition: a field correction has already reached the listener through another provenance path.

Restore validates that an equivalent record:

- Is a report.
- References an existing non-equivalent record.
- Matches actor ownership, fact lineage and payload.

It does not establish that the target was actually a semantic correction replacement.

### Executed witness

```python
a = w.observe("a", "f", details={"x": 1})
d = w.observe("d", "f", details={"x": 1})

r1 = w.report("a", "b", a)
r2 = w.report("d", "b", d)

snapshot = w.snapshot()

snapshot["records"][r2]["equivalent_to"] = r1

restored = KnowledgeWorld.restore(snapshot)
```

Neither delivery was a correction. They represent independent communication of matching information.

All six implementations accepted the fabricated equivalence marker.

Because `view(current_only=True)` excludes equivalent deliveries, the mutation can suppress an independently delivered record from the actor's current view.

This is a meaningful integrity problem, not a cosmetic discrepancy.

**Constitutional basis:** Independent observations and relay provenance must remain distinguishable; correction must remain explicit; persistence must fail closed on invalid state.

**Recommendation:** Determine the minimum evidence required for an equivalent-delivery marker to be valid. At a minimum, investigate whether the equivalence target must actually be a field-correction replacement that predates the equivalent delivery.

Do not assume additional persisted metadata is necessary until the limits of the existing representation are tested.

---

### IR-008 — Exact delivery identity conflates different requests

**Severity:** Medium  
**Evidence:** Independently demonstrated behavior; desired semantics require clarification  
**Source:** `core.py:171–190`, `390–416`.

When runtime creates a redundant equivalent correction, it clears the new record's correction edges:

```python
supersedes_ids = []
field_supersedes = {}
```

This is understandable: the semantic replacement already exists, so the new delivery must not apply the same correction again.

However, `_find_exact_delivery` subsequently identifies deliveries using stored correction edges, source record and payload. It does not include the equivalent marker in its identity comparison.

I executed the following sequence:

| Step | Operation |
|---|---|
| 1 | Actor B receives original information |
| 2 | B receives a field correction from A |
| 3 | B receives the equivalent correction independently from D |
| 4 | D retries the equivalent correction |
| 5 | D delivers the same source and payload without requesting correction |

The exact equivalent-correction retry at step 4 correctly returned the existing delivery ID without changing the state.

At step 5, the uncorrected delivery also returned the existing equivalent-delivery ID. No new record was created.

All six implementations behaved this way.

This is not necessarily wrong if the intended delivery identity is primarily source and payload. However, the runtime's explicit inclusion of correction arguments in `_find_exact_delivery` suggests that different correction requests are intended to be distinguishable.

**Human decision required:** Are a plain report and an equivalent correction report from the same source, with the same payload, considered identical deliveries?

The implementation should not make that decision implicitly through loss of operation identity.

---

### Additional retry verification

I challenged both policies with whole-correction report retries and delayed equivalent corrections following the original field correction.

| Tested behavior | Restrict | Align |
|---|---|---|
| Whole correction after partial correction | Controlled rejection | Accepted |
| Exact repetition of whole-correction request | Controlled rejection | Existing ID returned |
| State preserved on exact whole-report retry | Yes | Yes |
| Late equivalent field-correction delivery | Accepted | Accepted |
| Exact retry of late equivalent delivery | Existing ID returned | Existing ID returned |
| Restore after these operations | Successful | Successful |

This is a positive result for both candidates.

The align policy allows a later equivalent delivery even after the original record has been wholly superseded. The implementation achieves this through the redundant-correction path, which bypasses new correction admission and stores an equivalent delivery without applying new correction edges.

I do **not** classify that behavior as a demonstrated defect. It can legitimately preserve late-arriving provenance without reapplying a correction.

The question for the owner is whether the existing correction can still serve as the equivalence target after later changes to the original record or replacement chain.

---

## 9. Additional fail-closed and information-integrity findings

### IR-009 — F001 does not cover all malformed provenance ancestors

**Severity:** High  
**Source:** `core.py:157–169`, `570–637`.

The targeted F001 patch is correct for an absent ancestor ID. It does not protect against every malformed ancestor structure.

I independently demonstrated two additional exceptions.

| Snapshot mutation | Observed outcome |
|---|---|
| Source record identifier replaced with a JSON list | `TypeError: unhashable type: 'list'` |
| Earlier-traversed ancestor missing its `source_record` key | `KeyError: 'source_record'` |

All six implementations exhibited these exceptions.

The second witness is important because it exposes a validation-order dependency: a record can be traversed as an ancestor before the validator has checked that ancestor's required keys.

**Recommended approach:** Investigate validating structural record shape and reference types before performing relational graph traversal.

Do not simply catch every `TypeError` or `KeyError` and label it corruption.

This recommendation does not invalidate the narrow F001 repair. It limits the strength of any broader claim that F001 makes provenance validation comprehensively fail closed.

---

### IR-015 — JSON payload type substitution

**Severity:** High  
**Source:** `core.py:45–56`, `384–385`; `research/formal_contract_stage1.py:12–19`.

I executed this public-operation witness:

```python
source = w.observe(
    "a", "f",
    details={"x": True},
)

report = w.report(
    "a", "b", source,
    details={"x": 1},
)
```

Every implementation accepted the report.

Python considers these equal:

```python
True == 1  # True
```

Strict JSON, however, represents booleans and numbers as different value types.

Consequently, the listener can receive a JSON value of a different type from the one held by the source actor.

Whether the host treats these types differently is application-dependent, but a host-controlled information system must not silently assume they are interchangeable.

The independent Stage 1 predicate uses the same general Python equality semantics, so it can share this blind spot.

**Recommended test:** Independently vary scalar types, nested values and list elements across source and report payloads. At minimum, distinguish booleans from numbers.

**Expected behavior:** Reject information substitution unless the product contract explicitly defines that type equivalence.

This is unrelated to the two proposed repair deltas and should remain a separately bounded finding.

---

## 10. Scientific methodology and executable specifications

The existing methodology has several strong properties. It separates the implementation from its declarative specifications, retains original failures, factors independent candidate changes, uses deterministic finite domains and explicitly avoids requiring Ghost to win.

Those qualities should be preserved.

### Domain limitations

| Experimental family | Cases | Principal limitation |
|---|---:|---|
| Provenance | 1,024 | Small fixed graph and restricted payload domain |
| Correction | 2,197 | At most one correction edge per record |
| Equivalence | 2,305 | Limited interaction with correction histories |
| Public transition traces | 273 | Short selected histories with repeated common prefixes |

The Stage 2 correction generator is exhaustive over its declared coordinate space. It is not exhaustive over the public correction contract.

That distinction is explicitly acknowledged in the original documentation and is scientifically appropriate.

However, the newly demonstrated defects establish that several excluded dimensions are material rather than merely hypothetical.

### IR-010 — The align oracle contains a concrete labeling defect

**Medium — Executable specification**

**Source:** `research/hardening_adjudication.py:19–33`.

The align-specific snapshot oracle checks whether partial correction targets intersect the set of previously observed whole corrections, and then updates that set:

```python
if whole.intersection(r["supersedes_fields"]):
    return True

whole.update(r["supersedes"])
```

It does not check the intersection between the whole and partial correction edges of the current record.

I constructed a snapshot containing one replacement record that names the same target in both correction types.

The Stage 2 checker correctly labeled it:

```text
WHOLE_FIELD_OVERLAP
```

But the align-specific expected snapshot function returned:

```text
False
```

Here, `False` means the snapshot is expected not to be rejected.

The actual align implementation correctly rejects the same-event overlap through its retained validation rule.

**Therefore, the oracle and candidate demonstrably disagree outside the current finite generator.**

This was not detected because the correction generator at `research/formal_contract_stage2.py:116–145` permits only one selected correction edge per record.

The existing Stage 3 mixed-same-event trace does not eliminate this finding: that trace tests public admission, not the align snapshot oracle's handling of a malformed persisted record.

**Recommendation:** Add the direct same-event intersection requirement to the independent snapshot specification, then extend the generator to include multi-edge records.

### Oracle independence assessment

There are three distinct meanings of independence here:

| Independence type | Assessment |
|---|---|
| Separate implementation | Substantially demonstrated |
| Separate execution | Independently reproduced in this review |
| Independent determination of intended policy | Not established |

The coordinate labels and executable predicates provide useful cross-checks. They do not independently establish that the selected mathematical relations fully express the product constitution.

In particular, both the candidate and the align-specific oracle assume that actor-index order is meaningful without checking all prerequisites for that assumption.

Agreement between independently written implementations of the same incomplete assumption does not validate the assumption.

---

### IR-011 — Coverage is stronger than the witness assertions

**Severity:** Medium  
**Source:** `runners/ghost_knowledge_core_hardening_qualification_v3.sh:211`.

The temporary coverage witness test exercises the bounded snapshot and transition cases. It verifies accepted snapshot roundtrips and checks aggregate exception counts.

However, it also contains broad handling of controlled `KnowledgeError` outcomes:

```python
except Error:
    pass
```

Within the public-operation replay, it does not independently assert every expected return ID, admission result, state transition and rejection atomicity condition.

A branch can therefore be exercised without its intended semantics being established by this particular test.

This finding requires careful qualification: the separate `adjudicate()` implementation at runner lines 149–208 performs substantially stronger semantic comparisons.

I am **not** claiming the original experiment lacks semantic verification. Rather, the reported coverage percentage and the semantic assertions are produced through different verification paths.

A stronger qualification design would execute the full semantic adjudication under coverage, retaining exact per-case expectations while measuring the branches traversed.

That would reduce duplication and make the relationship between coverage and behavioral verification clearer.

---

## 11. Historical attribution and engineering complexity

### Historical regression adjudication

The preserved v2 forensics evidence attributes the original candidate regression failures to one test:

```text
tests/test_residual_complexity_attribution.py
::test_result_is_exhaustive_and_exact
```

The baseline passed the 347-test cohort. Each modified candidate recorded one failure.

The test required historical Ghost metrics to remain fixed at 483 AST statements and 181 decision nodes, despite the candidate source having changed.

Separating the frozen historical assertion from prospective source attribution is justified, provided the historical assertion remains reproducible and mandatory.

My reconstruction and execution confirmed that it does.

### IR-014 — Structural metrics are not engineering budgets

**Severity:** Medium  
**Source:** `research/residual_complexity_attribution.py:70–87`, `117–206`; `tests/test_residual_complexity_attribution.py:24–38`.

**Independently verified structural cost**

| Implementation | Statements | Decisions |
|---|---:|---:|
| Baseline | 483 | 181 |
| F001 only | 485 | 182 |
| Restrict only | 485 | 182 |
| Align only | 485 | 182 |
| Combined restrict | 487 | 183 |
| Combined align | 487 | 183 |

**Combined statement increase:** +0.83%  
**Combined decision increase:** +1.10%

These are small structural changes.

I found no new external dependency, public method, unrelated feature or unjustified architectural layer in either repair.

The qualification limitation is that the prospective attribution test checks whether structural accounting reconciles with source counts. It does not impose an approved maximum increase.

A large implementation could still pass attribution if every additional statement were correctly categorized.

Furthermore, function-level attribution assigns `_validate_restored_state` to persistence. This is structurally consistent with the selected method but does not isolate how much of that function is specifically responsible for correction integrity.

**Recommendation:** Keep the existing exact attribution mechanism. Add narrowly defined engineering budgets only when qualifying changes for production.

Do not redesign the attribution system merely because it is not a complete maintainability metric.

---

## 12. Performance and memory review

### IR-012 — The measured workload misses the modified correction branches

**Medium — Insufficient cost evidence**

The qualification runner uses a common workload consisting of one observation, 64 reports to different listeners, actor views and strict snapshot restore.

**Source:** `runners/ghost_knowledge_core_hardening_qualification_v3.sh:217–225`, `257–272`.

The preserved measurements are:

**Archived median workload latency** — Milliseconds, seven repetitions per candidate (underlying chart data).

| Candidate | Median (ms; original chart display) | Median (ms; underlying data) |
|---|---:|---:|
| Baseline | 4.001 | 4.000508 |
| F001 only | 3.943 | 3.943438 |
| Restrict only | 3.816 | 3.816289 |
| Align only | 3.838 | 3.838085 |
| Combined restrict | 3.948 | 3.947617 |
| Combined align | 3.870 | 3.870235 |

All six recorded the same median Python allocation peak: **218,848 bytes**.

I reproduced the canonical output hash of this workload:

`4557f5ebda3599a009bea41c82e7b78ac787b0e08edf3dffe0b733d8d76562b9`

I did not independently benchmark its execution time or memory consumption.

### What the archived measurements support

The evidence supports matched-output telemetry for this particular common reporting workload. Alternating execution order, separating latency from allocation tracing, and retaining raw samples are all appropriate methodological decisions.

### What the measurements do not support

The workload creates no partial or whole corrections.

Consequently:

- Restrict's new whole-correction check is not meaningfully exercised.
- Align's new actor-order lookup is not exercised.
- Provenance depth remains shallow.
- Actor-local correction history does not grow.
- No performance budgets were approved.

The slightly lower candidate medians therefore do not establish that the repairs improve performance.

### Source-derived scaling analysis

Restrict reuses the existing field supersession index. Its newly added dictionary membership test is ordinarily constant time.

Align performs two `list.index()` operations for each relevant overlapping correction target.

Let:

- $n$ be an actor's record count.
- $k$ be the number of qualifying overlapping correction relationships.

The newly introduced order-search work can grow as:

$$O(kn)$$

When $k$ grows proportionally with $n$, this can contribute quadratic work.

**Theoretical added order-search work** — Illustration of scaling, not measured latency.

| Original graph axis or series | Underlying explanation |
|---|---|
| Horizontal axis | Actor history size |
| Vertical axis | Added work |
| Repeated list searches | Increasing quadratic curve when $k$ grows proportionally with $n$ |
| Position-map approach | Increasing linear line |

The original graph was a schematic illustration, with no numerical measurements or axis units. Its repeated-list-search curve was the SVG quadratic path `M44 185 Q182 185 320 35`, and its position-map line was `M44 185 L320 158`.

The total restore implementation already has other potentially quadratic traversal paths. I therefore do not claim that the align candidate changes the overall asymptotic complexity class of restore.

The narrower conclusion is that it introduces additional avoidable history-dependent searching.

**Recommendation:** Benchmark the actual modified paths using actor-local histories of increasing size, and compare the existing list-search implementation against a position-map implementation only if measurements justify the latter.

---

## 13. Compatibility, migration and rollback

### IR-013 — Both policies require explicit compatibility adjudication

**High — Unresolved**

The candidates change different boundaries:

| Compatibility dimension | Restrict | Align |
|---|---|---|
| Public method signatures | Unchanged | Unchanged |
| Snapshot version | Remains v4 | Remains v4 |
| Field-then-whole runtime admission | Narrowed | Preserved |
| Field-then-whole restore admission | Existing restriction retained | Expanded |
| Existing valid v4 snapshots | Expected to remain compatible | Expected to remain compatible |
| Previously emitted unrestorable snapshots | Remain unrestorable | Some become restorable |
| Rollback to baseline after new mixed history | Cannot recover mixed history | Cannot restore newly accepted mixed history |

The rollback consequence for align is particularly important.

A save can be successfully restored under align and subsequently become unusable after reverting to the baseline implementation.

Because both use `SNAPSHOT_VERSION = 4`, the version number alone would not identify the changed acceptance semantics.

Whether that requires a version increment depends on the owner's compatibility policy. It cannot be silently assumed that retaining the same serialized fields makes the change backward-compatible.

### Legacy migration concern

**Source:** `core.py:519–526`.

The migration logic for versions 1, 2 and 3 unconditionally initializes:

```python
record["supersedes_fields"] = {}
record["equivalent_to"] = None
```

I constructed a synthetic version-3 snapshot containing partial correction data and verified that all six implementations erased those field supersession edges during migration.

This demonstrates the migration behavior, but it does **not** establish that an authentic historical version-3 snapshot was defined to contain those edges. The necessary historical schema evidence is not available in this review archive.

Therefore, this remains a compatibility investigation rather than a confirmed historical data-loss regression.

### Required compatibility qualification

Use genuine saves generated by the actual historical implementations, including nonempty v1, v2 and v3 states, and representative v4 states with correction and equivalence histories.

Verify expected normalized state, historical views, current views, provenance, counters and behavior after resumed execution.

For align, explicitly test saves created under the new policy against the previous implementation.

For restrict, test previously accepted host operation sequences and determine which applications would now encounter controlled rejection.

A backup alone is not a sufficient rollback plan if new application state becomes unreadable by the older implementation.

---

## 14. Architectural boundary assessment

- **Per-actor information ownership:** Preserved by the proposed source changes.
- **Host perception and behavior authority:** No new autonomous decision-making or perception policy.
- **Historical record immutability:** Neither repair rewrites existing records.
- **Downstream correction locality:** No automatic propagation introduced.
- **Public API expansion:** None introduced.
- **Dependency expansion:** None introduced.

Neither proposed repair violates the core architectural scope.

The discovered problems concern the system's existing responsibilities: information identity, causal history, correction admission, persistence and fail-closed validation.

There is no demonstrated need for an LLM, graph database, event-streaming service, external server, confidence model or new gameplay subsystem.

### Architectural weakness worth investigating

Runtime admission and restore independently enforce overlapping sets of correction rules.

That duplication is not automatically bad. Runtime admission evaluates a new operation, whereas restore validates an entire persisted state. Those are different responsibilities.

The problem is that no sufficiently complete shared invariant currently establishes their consistency.

The F002 defect demonstrates the consequence: a runtime operation can be legal according to one boundary and illegal according to another.

A small shared declarative correction invariant, or an independently verified pair of equivalent invariants, would be preferable to simply merging both validators into a large generic function.

I would not authorize such a refactor without first demonstrating that it removes meaningful duplication or prevents additional divergence.

---

## 15. Separate candidate verdicts

**F001 — Provenance only**

**Eligible for further qualification**

Correctly addresses the targeted missing-ancestor defect. Small scope, reproducible evidence and no observed regression attributable to the repair. Broader malformed-provenance weaknesses remain separate.

**F002 — Restrict only**

**Insufficient evidence**

Technically resolves the original inconsistency while retaining the selected restore profile. Owner authorization, changed runtime behavior and compatibility qualification are still required.

**F002 — Align only**

**Blocked**

The new chronology-dependent restore rule accepts impossible target acquisition order. The policy-specific snapshot oracle also contains a demonstrated labeling defect.

**F001 + Restrict**

**Insufficient evidence**

Both original bounded defects are resolved. The unresolved F002 policy and compatibility questions prevent a stronger verdict.

**F001 + Align**

**Blocked**

Resolves the original bounded defects but inherits the align chronology and specification deficiencies.

These verdicts apply to further qualification, not production promotion.

I would not disqualify F001 merely because the existing correction subsystem has additional inherited weaknesses. Doing so would unnecessarily couple two technically distinct repair decisions.

Likewise, I would not select restrict merely because align currently has a more substantial qualification blocker. That would substitute engineering convenience for an explicit product-contract decision.

---

## 16. Recommended minimal next experiment

### Correction-history consistency and snapshot reachability

The next experiment should not be another broad hardening campaign.

It should specifically investigate whether correction histories accepted by restore are consistent with the histories generated by public operations.

The central hypothesis is:

> A validated actor-local acquisition order, combined with explicit correction admission invariants, may be sufficient to enforce the relevant correction-history consistency requirements without introducing a new persistence structure.

This hypothesis is not yet established.

### Experimental protocol

1. **Freeze all existing evidence**

   Retain the baseline, six candidate hashes, existing experimental results, independent findings and original counterexamples. Do not overwrite previous results.

2. **Repair the research oracle first**

   Add target acquisition order, same-event whole/field overlap and mixed-edge chronology to the executable specification. Keep restrict and align as separate policy profiles.

3. **Generate a small, genuinely adversarial finite domain**

   Use three or four records with two fields, multiple correction edges per record, every actor-index permutation, observation/report combinations, valid and invalid references, and equivalent-delivery relationships.

4. **Compare runtime-reachable and restore-accepted states**

   Generate legal public-operation traces independently. Compare their resulting snapshots with the separately generated persistence domain. Classify unreachable accepted states and reachable rejected states individually.

5. **Exercise persistence inside the operation sequence**

   After every accepted transition, serialize, restore and continue execution on the restored instance. Compare return IDs, state, provenance, status views, current views and rejection behavior.

6. **Measure affected-path costs**

   Benchmark correction-heavy actor histories, long provenance chains and mixed whole/field restore cases. Record repeated paired measurements and allocation telemetry against predeclared budgets.

7. **Adjudicate before implementing production changes**

   Determine whether the existing snapshot representation is sufficient, which correction policy is intended, and whether additional implementation work is justified.

### Required witness matrix

| Witness | Expected qualification requirement |
|---|---|
| Missing indirect provenance ancestor | Controlled rejection |
| Partial correction cycle | Controlled rejection |
| Mixed correction cycle | Controlled rejection |
| Forward correction target | Controlled rejection |
| Same-event whole/field overlap | Controlled rejection under both proposed policies |
| Legitimate field-then-whole correction | Restrict rejects; align accepts and restores |
| Whole-then-field correction | Reject new correction atomically |
| Independent late equivalent delivery | Preserve explicit provenance without duplicate correction |
| Exact correction retry | Same return ID and unchanged state |
| Multi-target invalid correction | Entire operation rejected atomically |
| Reordered acquisition history | Reject when ordering invariants are violated |
| Legacy migration | Preserve the historically defined authoritative state |
| Restored-world continuation | Equivalent future operation behavior |

### Scientific completion criteria

The experiment should be considered useful if it determines where either policy succeeds or fails. It should not require a particular candidate to win.

A failure to establish actor-order sufficiency is a legitimate scientific result.

The inherited malformed-provenance and JSON-type findings can be investigated independently. They do not need to inflate the scope of this correction-history experiment.

---

## 17. Human contract decisions required

The product constitution does not provide an unambiguous answer to every interaction between whole correction, partial correction and equivalent delivery.

The following decisions should be explicitly documented before either F002 policy progresses toward production.

**Decision A — Can a partially corrected record later be wholly superseded?**

This is the primary distinction between restrict and align. Neither decision is inherently incompatible with deterministic, host-controlled knowledge ownership.

**Decision B — What does whole supersession replace?**

Consider:

```text
Original information
A: x = 1, y = 1
        |
        v
Partial correction of A.x
B: x = 2
        |
        v
Later whole correction of A
C: x = 3, y = 3

Under existing align semantics:
Record B remains current: x = 2
Record C remains current: x = 3, y = 3
```

A whole correction of A does not automatically supersede B.

I consider that defensible under the constitution because corrections must remain explicit and conflicts must coexist unless the host explicitly resolves them.

But it should be documented. A user could reasonably interpret whole correction as replacing the entire corrected lineage, which would imply different behavior.

**Decision C — Is actor-index order authoritative acquisition order?**

If yes, restore must validate relevant chronology invariants.

If not, align cannot rely on actor-index position to determine correction legality.

**Decision D — What constitutes identical delivery?**

The contract must clarify whether correction arguments distinguish operations even when their source and payload are identical.

**Decision E — What is the compatibility policy for changed restore semantics?**

The owner must determine whether an expanded v4 acceptance profile is permitted or whether a versioned contract change is required.

None of these decisions should be made implicitly by the qualification runner.

---

## 18. Missing evidence and verification limitations

The supplied archive was sufficient to reproduce substantial portions of the hardening research. It was not sufficient to establish complete production qualification.

The unresolved evidence includes the complete pinned repository tree and integration dependencies, genuine historical save fixtures, independently authenticated historical commit objects, full platform-specific regression execution, approved performance and memory budgets, and a demonstrated rollback procedure.

The preserved coverage JSON and qualification XML matched the supplied archive manifest. Their original export classification nevertheless identifies them as copied rather than independently pinned artifacts.

I did not independently regenerate the complete coverage reports, run the original Termux qualification shell script, verify Unity compilation, exercise HTTP integration, or perform a production performance benchmark.

I deliberately did not execute the original shell runner wholesale because it includes repository-changing operations outside the scope of this review.

I also did not conduct an exhaustive manual audit of every unrelated research module or test file contained in the archive.

### Independent execution artifacts

I have packaged the independently written verification runners, new counterexample executions, regression logs and reproduced historical attribution output.

**[Download Cycle 1 independent verification evidence](GKC_cycle1_independent_verification.zip)**

ZIP · Python runners, execution logs, historical JSON and reproduction instructions

These are external review artifacts. They are not production patches and do not modify the repository.

---

## 19. Final scientific and engineering assessment

| Review dimension | Determination |
|---|---|
| Evidence package integrity | Verified against supplied manifest |
| Original defect reproducibility | Verified |
| Candidate isolation | Verified |
| Historical complexity reproduction | Verified, including exact result hash |
| Bounded experimental outcomes | Independently reproduced |
| Complete contract correctness | Not established |
| F001 repair validity | Supported within its targeted scope |
| F002 restrict validity | Conditionally supported |
| F002 align validity | Current implementation blocked |
| Architectural scope | Preserved |
| Performance qualification | Insufficient |
| Compatibility qualification | Insufficient |
| Production promotion | Not authorized |

The underlying research has accomplished something technically meaningful: it has isolated genuine inconsistencies between runtime admission and persistence, preserved their evidence, and produced independently reproducible repair candidates.

The new counterexamples do not negate those achievements. They demonstrate precisely where the current experimental boundaries are insufficient.

The most promising engineering observation from this review is that several apparently separate correction-integrity defects may share one missing invariant: **a persisted correction must reference information that was legitimately acquired before that correction occurred.**

If that invariant can be established using the existing actor-local state representation, Ghost Knowledge Core may be able to strengthen its persistence boundary without materially expanding its architecture.

That is a narrower and more defensible research direction than adding a general-purpose history engine or continuing to accumulate isolated validation checks.

**My final recommendation is to separate F001 for independent qualification, preserve both F002 policies as research candidates, correct the executable specification, and investigate chronological consistency before selecting a correction policy.**

No repository changes or production promotion are authorized by this review.
