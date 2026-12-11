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
