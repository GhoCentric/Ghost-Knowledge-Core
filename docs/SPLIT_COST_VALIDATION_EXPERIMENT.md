# Split-cost validation experiment

This experiment tests the state-boundary assurance hypothesis without changing
production Ghost.

It separates two roles:

1. a deliberately shallow structural restore that reconstructs current snapshot
   containers but does not validate semantic graph invariants,
2. Ghost's existing strict restored-state validator.

The experiment asks:

- Do normal runtime operations require the strict restored-state validator?
- Which deliberately injected semantic corruptions pass shallow reconstruction
  but are rejected by strict Ghost validation?
- What is the approximate cost of shallow reconstruction versus strict
  verification at fixed actor counts?

The shallow restore is **not** proposed as production-safe. It is a control.

The injected fault set targets current Ghost invariants including actor-index
consistency, provenance/source consistency, fact lineage, invented report
payload, provenance cycles, supersession boundaries, equivalent-delivery
integrity, counter consistency, and restored-record shape.

Timing is telemetry only. Detection and runtime-path separation are the
scientific result.

Falsification pressure:

If the shallow control catches essentially the same faults, or if strict
validation is inseparable from ordinary runtime behavior, the separate
assurance-layer hypothesis is weakened.
