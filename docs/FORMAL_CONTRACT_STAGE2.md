# Formal Contract Extraction — Stage 2

Research-only bounded exhaustive adjudication. Authority of intent remains
`PRODUCT_CONTRACT.txt`; Stage 1 is frozen. This checker composes Stage 1's 12
predicates with 12 additional selected semantic predicates. It imports no
production or competitor implementation. Neither candidate is the oracle.

## Explicit finite domains

All cases are well-shaped v4 snapshots with finite integer payloads, canonical
IDs, matching counters, and consistent actor indexes. Each domain is exhaustive
only over its declared choices; the three domains are not a full cross-product.

| Family | Domain | Cases | Expected accepts |
| --- | --- | ---: | ---: |
| Provenance | One observation, two reports; each parent is root, either report, or absent; two owner, fact and payload choices per report | 1,024 | 4 |
| Correction | Three same-owner, same-fact observations; each has no edge or one whole/x/y/z correction to any of the three records | 2,197 | 191 |
| Equivalence | Two independent observations and two reports; each equivalence target is absent/null or one of four records; two listener, payload and fact choices per report | 2,304 | 80 |
| Equivalence kind witness | One observation with a self-equivalence edge | 1 | 0 |
| Total | | 5,526 | 275 |

The expected sets are calculated from finite coordinates, independently of the
checker that traverses encoded records. For whole cycles the labels enumerate
simple cycles, while the checker computes relational closure. All exact sets
must agree; case identities and encoded snapshots must be unique within each
family (distinct families may share a state). Expected counts are fixed.

## Additional predicates

| Code | Requirement |
| --- | --- |
| WHOLE_DUPLICATE | Each target has at most one whole replacement. |
| WHOLE_SELF | No self whole correction. |
| WHOLE_CYCLE | Whole correction graph is acyclic. |
| FIELD_DUPLICATE | Each target/field pair has at most one field replacement. |
| FIELD_SELF | No self field correction. |
| WHOLE_FIELD_OVERLAP | A wholly superseded record has no field correction in this snapshot profile. |
| FIELD_MISSING | A named field exists in the target. |
| EQUIV_KIND | Only reports carry an equivalence edge. |
| EQUIV_TARGET | Equivalence target exists and is not self. |
| EQUIV_LINEAGE | Equivalence target shares owner and fact. |
| EQUIV_CHAIN | Equivalence target has no equivalence edge. |
| EQUIV_PAYLOAD | Equivalent payload equals target payload. |

The overlap and equivalence predicates specify the existing v4 restored-state
profile, not a proof that runtime operations always preserve it. A later
transition experiment must investigate whether a permitted field correction
followed by a whole correction can violate this profile. Partial-only cycles,
combined correction cycles, temporal order, equivalence creation authority,
legacy schema, malformed input, nested/scalar edge cases and reachability are
not adjudicated here. A state satisfying these predicates is not necessarily a
state reachable through authorized operations. Some cases violate multiple
obligations, so detection of a case does not prove detection of every violation.

## Adjudication and evidence

Candidate rejection is compared with the independently specified expected
classification on this domain. An unexpected exception is an infrastructure or
candidate-runtime anomaly, not a successful detection; preserve its witness
and stop. Every completed case is logged with exact state, expected and actual
violation sets and candidate outcome/reason, with a stable digest. All
classification disagreements are preserved in full; representatives are ranked
by record count, relationship-edge count, serialized byte length and case ID
within each (candidate, expected class, obligation set) group. This is bounded
representative selection, not globally minimal counterexample reduction.
No competitive result gates completion. Coverage applies to the new model and
checker module; shell orchestration is not itself covered by Python coverage.
No timing claims, production changes, universal proof, or commercial claim.

## Forensic resume v2 — candidate exception policy

The first run stopped on a Ghost KeyError for a missing indirect provenance
ancestor. The original witness is preserved externally. Resume re-enumerates
all cases from the beginning, requires reproduction of that exact witness, and
records only the specifically identified Ghost KeyError ('absent', originating
in _provenance_actors, on a SOURCE-invalid snapshot) as a candidate error.
It is neither an acceptance nor a controlled rejection, and is counted as a
contract classification disagreement separately from false accepts/rejects.
All other unexpected exceptions still stop and preserve their witness. The
finite model, labels, tests and both candidate implementations are unchanged.
No defect repair or production promotion is authorized by this experiment.
