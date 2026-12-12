# State-boundary assurance hypothesis

This is a research hypothesis, not a product claim.

Ghost may be more valuable as test/assurance infrastructure than as an NPC runtime feature.

Candidate role:

> Put a deterministic state contract between subsystems during testing, then detect unauthorized propagation, stale overwrite, contradictory ownership, invalid correction/history edges, replay/restore divergence, and other cross-boundary state failures.

This resembles invariant checking, contract testing, model-based testing, and deterministic simulation testing.

Important limit:

Ghost has **not** yet shown that it can generically police arbitrary game-engine or subsystem state. Current evidence is specific to the knowledge/correction model. A future experiment must inject controlled cross-system leakage faults and test detection without expanding Ghost into a whole simulation engine.

Possible falsifier:

If a small ordinary assertion/property-test harness detects the same injected state-boundary failures with materially less integration and implementation burden, this hypothesis should be rejected.
