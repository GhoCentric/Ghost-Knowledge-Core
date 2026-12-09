# What we are trying to prove

Ghost Knowledge Core is supposed to be useful because it is small and easy to add to an existing NPC system.

We should not claim that until we measure it.

## 1. Is it lightweight?

Run:

```bash
python benchmark/scale_benchmark.py
```

The benchmark measures:

- how long it takes to build worlds with 100, 1,000, and 10,000 actors,
- the median time for a `view()` call,
- the median time for a `report()` call,
- how long `snapshot()` takes,
- how long `restore()` takes,
- snapshot size,
- Python memory allocated while building the test world.

These numbers do **not** prove Unity or Unreal performance. They give us a real baseline for the Python core.

## 2. Is it easy?

Run:

```bash
python demo/quickstart.py
```

That example uses the basic flow:

```text
fact -> observe -> report -> view
```

A new developer should be able to understand what happens without knowing the internals of Ghost Knowledge Core.

The real ease-of-use test will come later: give the project to someone who has not worked on it and see whether they can reproduce the basic flow without help.

## What we are NOT claiming yet

We are not claiming:

- that integration takes less than one hour,
- that it is faster than competing tools,
- that it is cheap enough for every game,
- that Unreal or Unity integration is already easy.

Those need separate evidence.
