# Ghost Knowledge Core

## Live browser demonstrations

### [GhoCore - Signal Run II (playable game)](https://ghocentric.github.io/Ghost-Knowledge-Core/signal-run/)

Recover two seals, evade patrols, and use decoys or radio jamming to influence what NPCs know. A turn-based tactical stealth game powered by actual Python implementations of Ghost and a conventional knowledge ledger, running side by side in the browser. Developer diagnostics let you compare behavior and timing.

### [Ghost Knowledge Core - Causal Information Demo (interactive visualizer)](https://ghocentric.github.io/Ghost-Knowledge-Core/)

Explore a step-by-step witness and police reporting scenario. Inspect which NPCs know each detail, watch reports and corrections travel, and try a causal what-if choice. This visualizer uses exported scenario data verified against the Python core; it is not a playable stealth game or a live Python engine benchmark.

Both are evaluation demonstrations, not a production SDK or evidence of a universal performance advantage.

Ghost Knowledge Core is a small deterministic knowledge layer for game NPCs.

- **Stop NPCs from magically knowing everything.**
- **NPCs only know what they actually perceive or are explicitly told.**
- **Keep your existing AI, behavior trees, dialogue, combat, and game logic.**

Its job is simple: **help each NPC know only what that NPC actually saw or was told.**

It does not control the NPC. Your game still decides what the NPC sees, whether it reports something, what it says, and what it does next.

## Why this exists

Games often keep important information in global state. That can make NPCs feel like they all know the same thing, even when only one of them should know it.

Ghost Knowledge Core gives each actor its own information history.

Example:

- NPC A sees a player steal a watch.
- NPC B does not see the theft.
- NPC A tells NPC B, "The thief had a blue shirt."
- NPC B now knows about a blue-shirted suspect because A told them.
- NPC C heard nothing, so NPC C still knows nothing about it.

The world can know the real truth the entire time without automatically giving that truth to every NPC.

## What it tracks

The core can store:

- **Facts** — what the host game says is actually true.
- **Observations** — what one actor directly saw or received from the game.
- **Reports** — information one actor passed to another.
- **History** — where information came from and how it traveled.
- **Corrections** — newer information can replace all or part of older information when the host game explicitly says so.

Different NPCs can hold different accounts of the same event. The core does not decide which NPC is right.

## What it does not do

Ghost Knowledge Core does **not** decide:

- what an NPC sees,
- whether an NPC calls police or tells somebody,
- what an NPC says,
- what an NPC does,
- who an NPC trusts,
- which conflicting report is more believable,
- quests, combat, navigation, emotions, or story direction.

Those decisions stay with the game.

The core only keeps information separated and moves it when the game tells it to.

## Small example

```python
from ghost_knowledge import KnowledgeWorld

world = KnowledgeWorld()

world.fact(
    "theft_001",
    subject="watch_17",
    predicate="taken_by",
    value="player",
)

seen = world.observe(
    "npc_a",
    "theft_001",
    details={"shirt_color": "blue"},
)

world.report("npc_a", "npc_b", seen)

print(world.view("npc_b").items)
print(world.view("npc_c").items)
```

NPC B gets the report. NPC C does not magically get it.

For the smallest runnable example:

```bash
python demo/quickstart.py
```

For the engine-facing reference contract, see `docs/ENGINE_INTEGRATION.md`.

## Current public operations

```text
fact()
observe()
report()
view()
snapshot() / restore()
truth()  # host-only diagnostic
```

## Demos

The repository includes runnable examples:

```bash
python demo/three_guards.py
python demo/multi_witness.py
python demo/ugly_chain.py
python demo/correction_supersession.py
python demo/partial_supersession.py
python demo/downstream_correction.py
python demo/branching_correction.py
python demo/out_of_order_correction.py
```

They show things such as multiple witnesses seeing the same event differently, reports traveling through several NPCs, corrections staying local until they are actually communicated, and save/restore preserving the information chain.

## Measure it

We do not want to call the core lightweight just because it is small.

Run the deterministic scale benchmark:

```bash
python benchmark/scale_benchmark.py
```

It measures operation timing, Python-side memory use, snapshot size, snapshot time, and restore time at several scales.

### Current measured result

Measured on my Android phone in Termux with Python 3.13:

```text
10,000 actors
10,122 records

build            268.3 ms
view() median      5.04 us
report() median    7.81 us
truth() median     3.20 us
snapshot           93.4 ms
restore           150.2 ms
snapshot size      2.50 MB
peak Python alloc. 8.16 MB
```

The actor-local fast-path change also improved the 1,000-actor workload by:

```text
build    47.69x
view()   59.44x
report() 54.03x
```

Correction-heavy workloads improved too:

```text
1,000 whole-record corrections: 32.71x faster
1,000 field corrections:        98.05x faster

5,000 whole-record corrections: 29.17 us mean each
5,000 field corrections:        35.91 us mean each
```

These are measurements of the standalone Python core on my phone. They are not claims about Unity or Unreal performance.

See `docs/MEASUREMENT_PLAN.md` for the benchmark scope and limitations.

## Current status

**Baseline version: v0.0.12**

The `v0.0.12` tag remains the frozen baseline. `main` now includes post-baseline test organization, measurement tooling, and the actor-local fast-path performance work.

This is an early standalone version pulled from the NPC knowledge work in GhoCentric-CMI. It is intentionally much smaller than that project.

The current baseline has been tested for actor isolation, report boundaries, conflicting witness accounts, provenance cycles, partial corrections, out-of-order correction delivery, idempotent retries, and exact snapshot/restore behavior.

No LLM is required.

## License status

This is currently a proprietary prototype/evaluation build. Publishing the source on GitHub does not grant a separate license to reuse or redistribute it.

If you want to evaluate Ghost Knowledge Core in a game project or discuss licensing, open a GitHub issue.
