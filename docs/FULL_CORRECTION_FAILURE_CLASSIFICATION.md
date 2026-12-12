# Full correction audit — failure classification

The full production correction corpus contains 55 extracted invariants.

- Ghost oracle: 55 / 55
- Current DIY candidate: 28 / 55 exact production-test compatibility
- Exact compatibility parity: 50.91%

The 27 failures are not all the same kind of failure.

This classification separates them into:

- **Behavioral semantics** — observable knowledge/correction behavior is wrong.
- **Fail-closed integrity** — malformed, contradictory, corrupted, or illegal state is accepted or fails with an uncontrolled exception instead of a deliberate refusal.
- **Persistence / migration** — snapshot-version or migration behavior is absent.
- **Exact compatibility blocked** — the current test stopped first on an error-message, identifier, or exact API-contract difference. This category does *not* grant substantive parity because later assertions in that same production test may not have executed.

The classification is intentionally conservative. The next experiment should isolate the compatibility-blocked tests so superficial mismatches cannot hide deeper semantic failures.
