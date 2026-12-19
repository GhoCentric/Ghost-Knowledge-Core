# Structural integrity v1 — research checkpoint, not promotion

Targets IR-009 and the structural portion of F001/IR-001. The independently
reviewed witnesses are a report with a list-valued source ID and a malformed
ancestor visited before its required keys are checked. A missing *well-typed*
ancestor is a relational condition and is not caught by a schema check.

## Protocol

Six source-hash-pinned implementations from hardening v3 are reconstructed in
isolated modules. Production code and product constitution are not changed.
The independent structural predicate assumes finite decoded JSON (string object
keys, JSON-safe values). It validates the v4 envelope, containers, record and
fact shape, identifier types, and reference-list element types before any
dereference. It does not test graph reachability, membership, chronology,
duplicate references, counter-to-record equality, or semantic legitimacy.
Strict integer representation of version and counters is a separate prospective
policy coordinate, not assumed settled. A v4 shape check is deliberately not
applied to legacy data: three valid legacy fixtures separately test migration.

The corpus includes a valid relay chain, empty state and a valid partial
correction with an equivalent delivery; malformed mutations are independently
classified when generated. All six record-map insertion orders are tested for
three-record states; larger states use four fixed orders. Actor-local index
order is never permuted. Each snapshot is restored directly and through an
isolated preflight wrapper that raises KnowledgeError on shape violations only,
otherwise invoking the original restore unchanged. No production patch is
installed and no exception is silently converted to a contract error. Input
mutation, exact valid restore, exception class, per-family totals, and
order-dependent outcome categories are retained. The raw JSONL contains sorted
snapshot objects plus explicit record order: reconstruct records in that order
before reproducing a case. Runtime probes separately test malformed inputs
and whether the world is unchanged; the wrapper is not a runtime repair.

An accepted malformed snapshot, unexpected exception, or order-dependent
status is evidence to adjudicate, not automatically an experiment failure.
The evidence gates test model/control consistency, exact valid restoration,
valid legacy migration, input preservation, repeat identity, raw evidence
accounting and protected repository scope. No winner or promotion is permitted.
Guarded rejection follows the predicate by construction; independent fixture
labels and valid controls test this limited classification, not completeness.

Finite examples do not prove general structural safety. This stage does not
test hostile Python objects, raw JSON parser behavior, arbitrary recursion,
resource exhaustion, or full migration rollback. Timing and complexity costs
of a production implementation are not measured. This is not a security
certification. Findings remain open pending engineering and independent review.
