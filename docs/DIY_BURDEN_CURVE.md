# DIY burden curve

This experiment asks a narrower question than the first DIY audit:

> At what requirement, if any, does a competent DIY implementation stop being cheap?

It does not compare Ghost to a deliberately weak baseline.

The DIY stages use inheritance/refactoring so code reuse counts in DIY's favor. Each stage adds one requirement:

0. actor-local dictionary
1. explicit reports
2. subset/invention guard
3. provenance
4. idempotent retry + cycle prevention
5. whole-record corrections
6. downstream correction isolation
7. exact snapshot/restore
8. partial-field corrections
9. out-of-order equivalent corrections
10. baseline/world-role vs acquired knowledge

At every stage the experiment records cumulative:

- nonblank/noncomment lines,
- AST statements,
- decision nodes,
- branch nodes,
- public methods,
- newly introduced failure modes.

There is no aggregate winner.

A shallow curve is evidence against Ghost differentiation.
A sharp bend identifies the specific requirement where reusable plumbing may become valuable.
