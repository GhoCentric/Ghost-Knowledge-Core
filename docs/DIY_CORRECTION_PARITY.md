# DIY correction parity probe

The burden curve identified corrections as the first large DIY complexity jump.

This probe asks the harder follow-up:

> Can a fresh DIY correction engine match representative production Ghost
> correction semantics while still remaining materially smaller/simpler?

The probe freezes Ghost as the behavioral oracle for representative cases:

- whole-record supersession,
- partial-field supersession,
- downstream isolation,
- listener-specific branching,
- snapshot/restore persistence,
- duplicate whole supersession rejection,
- duplicate field supersession rejection,
- out-of-order equivalent correction delivery,
- exact retry of that late delivery.

This is not yet full production equivalence. Restore-time corruption hardening and every
adversarial validation branch are broader in production Ghost than in this first probe.

No aggregate winner is produced.
