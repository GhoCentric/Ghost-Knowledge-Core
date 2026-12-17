# Component contracts — research draft v1

Authority: PRODUCT_CONTRACT.txt at ecc0e01. This draft does not change the product contract or authorize promotion. The human owner resolves ambiguities.

| Component | Accepted input | Output / mutation | Obligations / non-goals |
| --- | --- | --- | --- |
| fact / truth | Host fact ID, subject, predicate, JSON-safe payload | Fact ID / host-only copy; fact table only | No actor acquisition; no duplicate registration |
| observe | Explicit actor, known fact, nonempty JSON-safe details, optional correction edges | Observation ID; one actor record, index, counter | No inferred perception or automatic truth correction |
| report | Speaker, listener, possessed source, subset payload, optional correction edges | Report ID or existing delivery ID; listener-local append or no mutation | Provenance, no invention, no return to ancestor; no automatic broadcast |
| correction admission | Actor, fact lineage, named older records or fields | Validated explicit edges or controlled rejection | No history rewriting, foreign-owner/fact mutation, inferred correspondence |
| view | Actor, provenance/status/current filters | Detached actor-local projection | No host fact payload, no state mutation or behavior decisions |
| snapshot | Existing world | Detached JSON-safe v4 state | Exact history, counters and indexes; no repair |
| restore | Serialized state | Equivalent world or KnowledgeError | No silent repair; no uncontrolled missing-ancestor error; exact state and views |

## Cross-component obligations

- Every accepted public transition from a valid state must yield a restorable state; rejection must be atomic.
- Observations and reports must agree with record/index/counter invariants and view projections.
- Source lineage, historical payload and actor ownership must survive persistence; correction is actor-local.
- Exact retries must preserve the state. Fact registration alone grants no actor knowledge.
- F001: missing indirect ancestors must yield controlled rejection; no broad exception suppression.
- F002: runtime and restore currently disagree about field-then-whole correction. Policy A retains the v4 disjoint profile and rejects the later whole correction. Policy B permits it if partial edges precede the whole edge in actor-local index order. B is a proposed changed restore profile, not authenticated history. Same-event overlap and whole-then-field remain prohibited. Explicit owner policy choice required; no silent contract change.

## Review workflow

Every cycle records predecessor, scope, design, implementation, verification, findings, review status and integration decision. A separate reviewer session receives product contract, this draft, candidate diffs, results and exact witnesses without a preferred winner. Review must challenge policy ambiguity, compatibility, independent labels, chronology assumptions, and uncovered cases. A fresh session is not proof of cognitive independence. No independent reviewer has yet been invoked. Record reviewer findings separately; unresolved or failed review blocks production promotion. The permanent roadmap promotion gate remains mandatory; this research commit is not production integration.
