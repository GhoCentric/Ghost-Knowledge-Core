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

5. **Mac/desktop Unity verification when available**
   - Interactive package import.
   - Play Mode scene.
   - Human-observed integration friction.
   - Real engine profiling.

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
