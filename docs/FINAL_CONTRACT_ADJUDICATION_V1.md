# Final contract adjudication v1

Research decision record. Production source, API, constitution and release tag
stay frozen. This selects a **prospective engineering target**, not a
scientifically declared winner or an authorization to publish a version.

## Owner direction, December 20, 2026

Start with Restrict. Preserve Align as a potential future extension if Ghost
demonstrates genuine product value and developers have a practical need for
more correction flexibility. Commercial success alone does not authorize a
switch: qualify changed semantics, versioning, existing saves, rollback,
cross-language implementation and developer-facing documentation separately.
Do not silently change the default contract for existing integrations.

## Prospective rules

1. Restrict + the prior provenance/runtime/structural boundary repairs.
   A whole replacement cannot overlap an existing field correction on that
   record. Reject atomically; host explicitly chooses allowed corrections.
   No automatic inference or deletion of history.
2. Add graph validation on restore after shape and relational validation:
   actor, counter, source, correction and equivalence ordering all matter.
   Graph feasibility is necessary, not a general proof of replay reachability.
3. Compare validated JSON values by semantic type recursively. Booleans are
   distinct from numbers. Strings remain distinct. Objects compare by keys
   and recursively equal values; lists are ordered, atomic in projection
   (not permission to select a subset of an array). Numerically equal ints
   and finite floats may match, including signed zero. Preserve the actual
   admitted value representation in persisted history; semantic equality is
   not byte equality. Apply consistently to report projection, delivery
   identity, correction matching, restored equivalence and view.has.
   Retain the existing view.has(key, None) key-presence semantics; changing
   this API requires separate authorization. The Python numeric model does
   not establish C# precision/range or a raw JSON parsing policy.
4. Independent plain reports never collapse into redundant correction
   deliveries. Explicit redundant field corrections can carry distinct
   provenance paths and must have a valid correction justification.
   At restoration require a local necessary witness (same actor/fact,
   earlier non-equivalent corrected target, matching typed payload, a
   requested-field witness could exist). This finite predicate does not
   reconstruct the original request; no invention of missing history.
   Distinct requests for subsets of already-replaced fields collapse in
   current v4; exact redundant-request identity granularity and any required
   persisted representation remain explicitly pending, not silently chosen.
5. Strict decoded v4 envelope remains the proposed restore boundary. Keep
   backup and original bytes; do not silently rewrite, delete, or normalize
   invalid history. Identify real release-created saves that conflict with
   the new contract. A failed upgrade is not a success; exact migration or
   an explicit, documented compatibility disposition is required before
   release. Current v1-v3 behavior remains unchanged in production; genuine
   legacy fixture qualification, version bump and final support/rollback
   policy are pending. Synthetic legacy probes are not historical evidence.

## Finite adjudication and release blockers

Read the pinned integrated checkpoint rather than repeat broad exploration.
Re-evaluate its 768 payload, 24 equivalence, 2 collision, 2 delivery-identity
cases against the selected rules, and reproduce the saved graph-feasible
unreached witness. The view.has assertion uses the same payload coordinate
set, with None's existing key-presence meaning. Test the 13 release-created v4
scenarios and one actual release-created semantically invalid save. This is
not a general proof or a patch; a research PASS means the comparison is
reproducible, even if the prospective contract is not satisfied.

Targeted implementation must close measured report/restore/view typed-value
disagreements, false equivalence admissions and plain-vs-correction aliasing,
retain positive redundant correction and independent-provenance controls,
and reject the preserved unreached witness without rejecting demonstrated
reachable controls. Preserve phase-appropriate historical exactness,
atomicity, correction, continuation and boundary regression evidence.
Decide schema/legacy/rollback/request granularity explicitly; no universal
migration promise or unauthorized deletion. Define workload/device budgets
before final performance qualification (previous observations alone are not
a budget). Independent review and explicit owner release authorization are
required. Keep exploration bounded to these named blockers unless a specific
new contradiction materially affects the product contract.

Commercial value remains unproven. Design the comparative witness scenario
against the frozen API; after a qualified release compare conventional and
Ghost-assisted implementation effort, differences in code/state and behavior,
testing, save/reload and operational costs. Keep host authority and preserve
language-neutral fixtures before a native C# port.
