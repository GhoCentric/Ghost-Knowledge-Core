# Ghost Knowledge Core roadmap

## Current sequence

1. **HTTP prototype transport benchmark**
   - Separate Ghost/JSON cost from actual localhost HTTP cost.
   - Measure latency, throughput, memory, and actor-count scaling.

2. **Cloud Unity validation**
   - Unity package EditMode tests: PREPARED.
   - GitHub Actions/GameCI workflow: PREPARED.
   - Target editor: Unity 6000.7.0f1.
   - Cloud execution: BLOCKED until a Unity Personal `.ulf` license can be generated once through Unity Hub and stored as GitHub Actions secrets.
   - After licensing exists, run the workflow and require actual Unity compile/test evidence before making a Unity compatibility claim.

3. **Playable browser demo**
   - Self-contained phone/desktop HTML demo: IMPLEMENTED.
   - Timeline data is exported from the verified Python bridge scenario.
   - Repository tests require exact data parity so the visual demo cannot silently drift from proven behavior.

4. **Developer-experience and competitor audit**
   - Setup steps.
   - Public API/concepts.
   - Integration lines.
   - Logic Ghost removes compared with building the same behavior manually.
   - Build a credible DIY dictionary/component substitute and measure where edge-case plumbing actually appears.
   - Measure an incremental DIY burden curve so we know exactly where complexity accelerates instead of comparing only final implementations.
   - When the burden curve identifies a complexity wall, run representative behavioral parity against that exact Ghost contract before treating the wall as product differentiation.
   - Separate baseline/world-role knowledge from acquired episodic knowledge in the audit; do not give Ghost credit for a public capability it does not currently expose.
   - Map developer terminology/substitutes (blackboards, knowledge graphs, world state, belief/memory stores, GOAP state) so competitor research is not limited by our own vocabulary.
   - Identify whether Python/runtime boundaries are a material adoption blocker before committing to a native port.

5. **Evaluation-license decision**
   - Decide what outside developers are legally allowed to do with the prototype.
   - Prefer an evaluation path that allows real prototyping without granting accidental production/redistribution rights.
   - Keep commercial/shipped-game licensing separate from evaluation permission if that best fits the product.
   - Update the repository license/status language only after the terms are intentionally chosen.

6. **Zero-Python native runtime decision**
   - Use the developer-experience audit to decide whether the core itself should be implemented natively in C#.
   - Do not translate Python line-for-line just to claim a port.
   - Freeze the observable behavior contract first.
   - Build parity vectors from the Python implementation and verified scenarios.

7. **Native C# parity implementation — if authorized by Step 6**
   - Implement the smallest idiomatic C# core that matches the frozen behavior contract.
   - Require exact parity for observations, reports, provenance, corrections, out-of-order delivery, actor isolation, and snapshot/restore.
   - Keep the native API tiny and engine-neutral.
   - Unity/Godot-facing adapters should consume the native core rather than require Python or HTTP.
   - Do not retire the Python reference implementation until parity evidence is complete.

8. **Mac/desktop Unity verification when available**
   - Interactive package import.
   - Play Mode scene.
   - Human-observed integration friction.
   - Real engine profiling.
   - If a native C# core exists by then, validate that implementation rather than the Python HTTP prototype.

## Anti-drift rule

Do not add unrelated AI, behavior, emotion, narrative, combat, quest, or world-simulation features just because they are possible.

The product remains:

> A small knowledge layer that prevents NPC information from becoming magically global.

## Future maintenance

### GitHub Pages Actions / Node runtime

The public Pages deployment currently succeeds, but GitHub reports a Node.js 20 deprecation warning for parts of the Pages action stack.

Track this as maintenance rather than a current blocker:

- periodically re-check the current releases of `actions/configure-pages`, `actions/upload-pages-artifact`, and `actions/deploy-pages`,
- update the pinned Pages action versions when upstream releases remove the deprecated Node runtime warning,
- re-run the Pages deployment after any action-version bump,
- verify the public browser demo still loads and the interactive controls still work,
- keep the Pages workflow warning-free when supported upstream versions make that possible.

Do not change working action versions merely to silence the warning unless the replacement versions are current and the deployment is re-verified.

## State-boundary assurance hypothesis

Research-only; do not pivot the product yet.

Test whether Ghost's strongest reusable value is assurance at state boundaries rather than NPC runtime behavior: detecting unauthorized propagation, stale overwrite, contradictory ownership, malformed history/correction edges, and replay/restore divergence between subsystems.

Required before any product claim:
- finish correction failure classification,
- isolate substantive failures from exact-compatibility blockers,
- build a minimal non-Ghost assertion/property-test competitor,
- inject controlled cross-system state-leak faults,
- compare detection, false positives, integration burden, and implementation complexity.

If ordinary testing catches the same faults more cheaply, reject this hypothesis.

### DIY substantive correction-integrity candidate

After compatibility unmasking, all 11 exact-compatibility blockers were confirmed surface-only. The next comparison must therefore target only substantive current-state gaps: 14 fail-closed integrity failures plus 1 behavioral-semantic failure. Keep legacy snapshot migration and cosmetic compatibility out of the candidate unless later product requirements justify them.

Measure the baseline DIY implementation plus the integrity add-on against the current 54-test correction contract (55 extracted tests minus the intentionally excluded legacy-migration case).

### Flattened DIY correction candidate

The layered hardened DIY reached 54/54 substantive current-state correction
parity, but its base-plus-addon metric may count shadowed methods. Flatten the
passing semantics into one standalone implementation with no inheritance or
runtime dependency on the prior DIY candidates. Re-run the same 54-test
contract, 100% statement/branch coverage, and structural no-duplication gates
before interpreting implementation-size differences.

### Residual complexity attribution

After the flattened DIY candidate reached 54/54 substantive current-state
correction parity at materially lower structural complexity than the full Ghost
core, attribute Ghost's remaining AST statements and decision nodes by
responsibility before authorizing another implementation experiment.

Require exhaustive attribution: every production statement and decision must
land in exactly one bucket, totals must reconcile to the full core, and
unattributed symbols fail the experiment. Compare the same buckets against the
flattened DIY candidate. Do not interpret bucket size alone as product value and
do not score an aggregate winner.

### Split-cost validation experiment

The residual-complexity attribution found that persistence/restore accounts for
most of Ghost's structural residual over the flattened 54/54 correction
candidate.

Test whether this is separable assurance value rather than mandatory runtime
complexity:

- prove whether ordinary fact/observe/report/view/snapshot paths depend on the
  strict restored-state validator,
- compare shallow structural reconstruction against strict Ghost verification
  on controlled persisted-state corruptions,
- measure strict-validation cost separately from reconstruction cost,
- keep timing as telemetry,
- reject the assurance-layer hypothesis if ordinary validation catches the same
  faults or strict validation cannot be separated cleanly from runtime behavior.

### Credible validator adversarial benchmark

The split-cost experiment established that strict Ghost validation is separable
from ordinary runtime behavior and catches semantic corruption missed by a
deliberately shallow structural restore.

That control was intentionally weak. Before treating assurance as differentiated
value, compare Ghost against an independently written credible semantic
validator that a competent developer could reasonably build from the snapshot
contract.

Requirements:

- freeze the credible validator before scoring,
- do not call Ghost private validation helpers,
- use a deterministic mutation corpus derived from state relationships rather
  than copied production test nodeids,
- compare detection by fault class,
- measure false positives on valid snapshots,
- measure validator AST/decision/line complexity,
- record validation latency as telemetry,
- never make Ghost winning a completion gate.

If a materially smaller credible validator catches essentially the same fault
set at comparable cost, weaken or reject the state-boundary assurance
differentiation hypothesis.

### Evidence consolidation and commercial direction

Maintain `research/README.md` as a concise, reproducible evidence index,
including negative outcomes, ties and limitations. The credible-validator
checkpoint showed detection parity (47/47 each, zero observed false positives
on seven valid states); it does not establish a differentiated product.

Qualitative developer feedback motivates, but does not validate commercially:

- native-runtime adoption: retain the existing native C# decision and parity
  steps; use an independent contract before porting, not line-for-line translation;
- visible information travel: a host-controlled witness/interception demo should
  show when a report was delivered or interrupted, and why actors remain unaware;
- player understanding and developer integration: test both with external users;
  do not infer willingness to pay or engine compatibility from comments.

### Formal Contract Extraction — Stage 1

Research only. Extract selected information-state obligations from the existing
product constitution into a separate executable specification. Use independently
constructed, well-shaped v4 snapshots and explicit expected violation sets.
Compare frozen Ghost and credible validators with the finite oracle; record
counterexamples without making either implementation winning a gate.

Subsequent stages must separately investigate transition/history validity,
remaining schema and correction/equivalence rules, independently specified
cross-language behavior vectors, native C# parity, and matched end-to-end costs.
A bounded executable specification is not a universal mathematical proof.
Do not authorize a production change, new public API, or product pivot here.


### Permanent research-to-production promotion policy

Research freedom is not production authorization. Successful experiments may
remain evidence, independent tools, optional examples/adapters, or separate
products. No research result automatically authorizes a core change. Promotion
requires a separately approved development step, with all applicable gates:

- Demonstrated necessity/value within the existing product constitution;
  compare simpler solutions and credible alternatives, preserving negative evidence.
- Explicit scope and observable contract; minimum implementation; no unrelated
  behavior, perception policy, narrative, or other architectural expansion.
- Reproducible evidence; preserve existing invariants, deterministic behavior,
  public compatibility, and fail-closed semantics, or explicitly approve a
  versioned contract change rather than silently changing the contract.
- Inspect duplication, dead code, complexity, dependencies and API surface;
  measure relevant runtime, memory and storage regressions against agreed budgets.
- Exact 100% statement/branch coverage for affected core code, adversarial tests,
  full regression, exact lineage, external backup, protected-file and scope gates.
- Explicit owner approval of the production promotion as a separate step;
  document limitations, evidence and rollback plan before merging.

The necessity test restricts promotion, not investigation. Research experiments
must protect production and must not require Ghost to win. These documented
rules do not themselves enforce every future commit; each promotion needs its
own executable gates and review.

### Complementary research tracks (no product pivot)

1. Formal correctness: independently specified state, transition and history
   predicates, counterexamples, cross-language conformance and native C# parity.
2. Computational efficiency: matched end-to-end work, scale, memory, storage,
   and complexity growth; no timing-only product claims.
3. Developer efficiency: compare credible alternatives under evolving gameplay
   requirements, including integration, maintenance, debugging and verification.
4. Observable gameplay value: host-controlled visible and interruptible
   communication, correction delivery, understandable consequences and player
   testing; only simulate information that matters to observable behavior.

These tracks extend the original information ownership, provenance, isolation,
transmission and correction hypotheses. They do not require four simultaneous
implementation branches or additions to the core. External feedback motivates
these tests but does not establish market demand or willingness to pay.

### Formal Contract Extraction — Stage 2

Research only: enumerate the declared finite provenance, correction and
semantic-equivalence domains; independently label their selected obligations,
compare frozen validators, preserve complete disagreement witnesses and record
smallest representatives within the enumerated cases. No aggregate winner.
Snapshot-level conformance is not historical reachability or universal proof.
After this stage, separately investigate transition/history validity, remaining
schema and scalar-equality semantics, native parity and applied experiments.

### Formal Contract Extraction — Stage 3

Research only: independently specify bounded public-event traces and compare
exact snapshots, returned IDs, actor-local views, authorized acquisition,
historical immutability, rejection atomicity, retry behavior and JSON
snapshot/restore. Freeze prior state validators and preserve Stage 2's 16
indirect-missing-source exception witnesses for separate production review.
Investigate the potential field-then-whole correction/restore inconsistency
without deciding the ambiguous promotion policy in advance. Preserve exact
counterexamples, report trace suffixes not executed after divergence, require
determinism, and never require Ghost winning. No production change authorized.
All four complementary tracks and the permanent promotion gate remain in force.

### Hardening adjudication and contract-bounded development

Research-only comparison of F001 missing-ancestor handling and F002 correction-ordering policies. Freeze the original Stage 2/3 evidence and compare isolated baseline, runtime restriction, and temporal restore alignment. Document component inputs, outputs, mutations, obligations and non-goals in COMPONENT_CONTRACTS.md. Maintain a machine-readable work ledger; require a separately recorded independent-session contract review before promotion. Review ambiguity, compatibility, exact witnesses, and limitations. Neither winning nor candidate regression success gates evidence publication; failed infrastructure/baseline reproduction does. Matched performance/memory and full affected-core coverage remain promotion requirements, not established by this cycle.

Retain the four complementary research tracks and investigate contract-bounded AI development as an adjacent hypothesis only. No core expansion or new product authorization.

### Hardening v2 — regression forensics and repair isolation

Preserve v1 evidence and separate provenance-only, restriction-only, alignment-only and combined repair candidates against the same archived test cohort. Record exact failing nodes and tracebacks; do not modify existing tests or authorize production. Retain independent review and the four complementary tracks.

### Hardening qualification v3

Separate frozen historical structural measurements from prospective attribution.
Replay the exact historical cohort before any promotion; live attribution must
reconcile with independently counted source nodes and approved complexity deltas.
Preserve v2 repair identities, run isolated coverage/regression and matched cost
telemetry. Unresolved coverage, budgets, compatibility, owner policy and review
remain promotion blockers. Production remains unchanged.

### Independent review Cycle 1 and chronological integrity

Preserve the independent report, evidence identities and all 16 finding IDs.
Investigate necessary chronological constraints and bounded public reachability
without new persisted state. Compare local backward edges against global
precedence feasibility and actual public-operation histories; verify continuation
across restore boundaries. Neither correction policy is approved. Keep remaining
review findings open, including provenance structure, equivalence and JSON
identity, oracle coverage, compatibility and cost. All four tracks and the
permanent promotion gate remain mandatory. No production change authorized.
