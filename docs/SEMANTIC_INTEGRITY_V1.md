# Semantic integrity v1 — research only

Targets IR-007, IR-008 and IR-015. All prior findings remain tracked; neither F002
policy is selected. No production or snapshot schema change. The finite research
predicate uses canonical JSON spelling for strict value identity; this distinguishes
boolean and number as well as integer and floating-point spelling, including signed
zero. The latter numeric distinctions are provisional and require a host contract
decision. Object projection recurses through objects; arrays are atomic. The
predicate is not a general JSON validator and assumes JSON-safe inputs.

For each of six hash-pinned implementations, cross 16 payloads against 16 payloads
in three contexts (768 probes), testing public admission and independently mutated
restoration. Record exact outcomes and rejection atomicity. Separately mutate
semantic equivalence across plain, whole and field correction targets, before and
after a later replacement. The local witness checks same actor/fact, typed payload,
prior target and at least one explicitly corrected field in that payload. This is
necessary under the proposed strict payload policy, not sufficient for complete
reachability; a witness does not establish authenticity. Distinct field requests
and plain versus equivalent reports are tested with exact serialized snapshots and
retry continuation after restore. Equal snapshots after different requests prove
non-injectivity in this bounded representation, not that preserving every request
is constitutionally mandatory. Historical request reconstruction cannot recover
information that was never persisted. No automatic migration or repair proposed.

The 100% coverage gate applies to the research predicate, not the runner. Cases are
not statistical trials. All labels are retained, not competitive pass/fail gates.
Full raw JSONL is external; representative witnesses and hashes are committed.
