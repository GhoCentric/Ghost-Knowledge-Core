# Hardening adjudication v2 — regression forensics

Research only. Preserve v1, its combined proposals, source hashes, evidence and
original 347-test comparator cohort at ecc0e01. Factor F001 and the two F002
policies into isolated source copies; no repair semantics or prior tests change.
Recover original logs when present, record hashes and exact failed node IDs.
Run all six candidates against the identical archived cohort with full traceback,
JUnit XML, and exit status; replay bounded snapshot and transition cases twice.
Combined candidates must reproduce the v1 counts and failure totals; baseline
must pass. Candidate failures remain evidence, not a publication blocker unless
infrastructure or exact reproduction fails. Capture full logs externally and
commit node IDs, attribution, hashes and witness evidence. No test is waived.
Attribution indicates which source delta triggers a failing node, not whether
the assertion is obsolete or the implementation wrong. Independent review,
policy authorization, affected-core coverage, matched costs and compatibility
remain pending. Candidate B order is not authenticated history. No promotion.
