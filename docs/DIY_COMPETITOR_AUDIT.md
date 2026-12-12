# DIY competitor audit

## Question

If Ghost Knowledge Core did not exist, how much work would a competent game developer need to recreate the useful part with ordinary dictionaries/components?

This audit is intentionally allowed to produce bad evidence for Ghost.

It does **not** ask whether Ghost can outperform a strawman. It asks where a credible DIY implementation is already good enough, where edge-case plumbing accumulates, and whether any Ghost-only capability matters enough to justify adopting middleware.

## Two lanes

### Lane A — directly aligned requirements

The DIY competitor is tested for actor-local acquired knowledge, explicit transfer, report boundaries, provenance, whole-record correction, downstream correction isolation, deterministic snapshot/restore, exact-delivery idempotence, and provenance-cycle prevention.

Ghost also supports harder edge cases the first DIY competitor deliberately does not implement, including partial-field correction and out-of-order equivalent correction delivery. Those count as Ghost advantages only if later developer evidence says they matter.

### Lane B — product-gap probe

Reddit feedback exposed a separate requirement: **baseline/world-role knowledge vs acquired episodic knowledge**.

Examples of baseline knowledge include what police are, what a job means, local laws/rules, and culturally assumed concepts. Examples of acquired knowledge include seeing a suspect go west or being told a shirt was gray.

The DIY competitor therefore includes a distinct `seed_baseline()` namespace.

Ghost Knowledge Core currently has no equivalent public operation. That is recorded as a **Ghost gap**, not silently credited to Ghost.

This experiment does not authorize adding baseline knowledge to production Ghost.

## No winner score

There is no aggregate "Ghost wins" score. The experiment prints code-size/decision telemetry, public-method surface, a capability matrix, a shared witness/dispatch/officer scenario, explicit DIY advantages, and explicit Ghost-only capabilities.

Run:

```bash
python -m research.diy_competitor_experiment
```
