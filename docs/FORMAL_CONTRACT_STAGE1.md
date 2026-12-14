# Formal Contract Extraction — Stage 1

Research-only executable relational specification; source of intent:
[`PRODUCT_CONTRACT.txt`](../PRODUCT_CONTRACT.txt), especially information
ownership, provenance, explicit correction and non-invention. The v4 snapshot
encoding is an adapter/domain choice, not a language requirement.

## Domain and obligations

Let R be the finite set of records, F the set of fact identifiers, A the
actor-index relation (with multiplicity), owner(r) the owning actor, and
source(r) the optional parent record. Payloads are nonempty JSON-shaped maps.
Inputs are well-shaped v4 snapshots with valid ID syntax and counters, except
where the named semantic relation is deliberately corrupted. No legacy schema,
malformed types, JSON numeric edge cases, or general untrusted-input checker
is claimed. Numeric equality follows the existing Python value convention for
this limited domain; cross-language scalar equality remains to be specified.

| ID | Predicate |
| --- | --- |
| OWN | A equals the multiset of (record ID, owner) pairs in R. |
| FACT | Every record fact reference belongs to F. |
| OBS | An observation has neither source record nor source actor. |
| SOURCE | A report's parent exists in R. |
| SPEAKER | A report's source actor equals its parent's owner. |
| LINEAGE | A report and its parent refer to the same fact. |
| PAYLOAD | Each reported key/value is present in the parent; nested maps obey the same subset rule, other values compare for equality. |
| RECORD_CYCLE | Following parent edges from a report never revisits a record. |
| ACTOR_REPEAT | Distinct records along a report's parent chain have distinct owners. |
| CORRECTION_TARGET | Whole/field correction targets exist in R. |
| CORRECTION_OWNER | Correction edges connect records of the same owner. |
| CORRECTION_FACT | Correction edges connect records of the same fact. |

These predicates are necessary, not sufficient, for full snapshot validity.
When a parent is absent, predicates requiring that parent's contents are not
evaluated. A record cycle is independently distinguished from repeated actors
on distinct records. Do not infer that every mutation is single-fault.

## Finite experiment

The checker imports no Ghost or credible validator implementation. A handwritten
fixture, 16 Cartesian cases (owner, speaker, fact, payload) and eight additional
witnesses define 24 cases. The expected violation sets are assigned from the
case construction, not from a candidate's output. Exact set equality is the
oracle self-check. Tests include recursive payload boundaries. This is a
bounded model exercise, not Lean verification or exhaustive proof over all
states. The two candidate validators are frozen and evaluated separately;
expected rejections are limited to this corpus, whose accepted case is intended
to satisfy the full v4 contract. Rejection reason and unexpected exception type
are preserved. Unexpected infrastructure/runtime errors stop the experiment.
Candidate disagreement is evidence rather than a completion failure.

## Not yet extracted

Exact schema/JSON/counter validity; correction uniqueness, ordering, field
membership, equivalence and correction cycles; public operation and view
semantics; historical immutability, explicit event authority, retry semantics,
locality over transitions, and exact persistence. A snapshot cannot prove an
observation was legitimately issued by the host. These are subsequent research
obligations, not missing features that this stage silently claims to verify.
