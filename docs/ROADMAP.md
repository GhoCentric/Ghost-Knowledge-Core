# Ghost Knowledge Core roadmap

## Current sequence

1. **HTTP prototype transport benchmark**
   - Separate Ghost/JSON cost from actual localhost HTTP cost.
   - Measure latency, throughput, memory, and actor-count scaling.

2. **Cloud Unity validation**
   - Add Unity package tests.
   - Add GitHub Actions/GameCI workflow.
   - Attempt real Unity package import/compile/test in cloud CI.
   - Treat Unity licensing/activation as an explicit gate, not an assumed success.

3. **Playable browser demo**
   - Small visual witness/dispatch/officer scenario.
   - Demonstrate asymmetric knowledge and explicit information flow.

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
