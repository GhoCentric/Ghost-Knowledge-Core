# Ghost Knowledge Core

Ghost Knowledge Core is a small Python tool for game NPCs.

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

It measures operation timing, Python-side memory use, snapshot size, snapshot time, and restore time at several scales. See `docs/MEASUREMENT_PLAN.md` for what these numbers do and do not prove.

## Current status

**Version: v0.0.12**

This is an early standalone version pulled from the NPC knowledge work in GhoCentric-CMI. It is intentionally much smaller than that project.

The current baseline has been tested for actor isolation, report boundaries, conflicting witness accounts, provenance cycles, partial corrections, out-of-order correction delivery, idempotent retries, and exact snapshot/restore behavior.

No LLM is required.

## License status

This is currently a proprietary prototype/evaluation build. Publishing the source on GitHub does not grant a separate license to reuse or redistribute it.

If you want to evaluate Ghost Knowledge Core in a game project or discuss licensing, open a GitHub issue.
