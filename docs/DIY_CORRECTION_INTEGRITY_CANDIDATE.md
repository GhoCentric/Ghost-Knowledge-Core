# DIY substantive correction-integrity candidate

The full 55-test correction audit separated failures into:

- 14 fail-closed integrity gaps,
- 11 exact-compatibility blockers,
- 1 behavioral-semantic gap,
- 1 legacy persistence/migration gap.

A follow-up unmasking audit showed all 11 compatibility blockers were surface-only.

This candidate therefore targets only the 15 substantive **current-state** gaps:

- the 14 integrity gaps, and
- the 1 behavioral-semantic gap.

It deliberately does **not** chase:

- exact Ghost error-message wording,
- Ghost record-number allocation,
- legacy snapshot migration.

The original representative DIY candidate remains untouched as the baseline.
The experiment measures the added implementation burden required to harden that
candidate to the current-state correction contract.
