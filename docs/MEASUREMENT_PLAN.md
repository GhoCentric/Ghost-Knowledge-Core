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

## Current phone result

Measured on my Android phone in Termux with Python 3.13 after the actor-local fast-path change:

| Actors | Records | Build | `view()` median | `report()` median | Snapshot | Restore | Snapshot size | Peak Python alloc. |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10,000 | 10,122 | 268.3 ms | 5.04 us | 7.81 us | 93.4 ms | 150.2 ms | 2.50 MB | 8.16 MB |

At 1,000 actors, the actor-local change measured:

```text
build    47.69x faster
view()   59.44x faster
report() 54.03x faster
```

The important scaling change was the build path. Before the repair, the 10,000-actor build took about 123.7 seconds on the same phone. After the repair it took about 268 milliseconds.

## Correction-heavy result

The separate correction benchmark measures one correction per actor, using both whole-record and field-level supersession.

At 1,000 corrections:

```text
whole-record: 913.1 ms -> 27.9 ms   (32.71x faster)
field-level: 3363.8 ms -> 34.3 ms  (98.05x faster)
```

At 5,000 corrections after the actor-local correction repair:

```text
whole-record total: 145.9 ms
whole-record mean:   29.17 us

field-level total:   179.5 ms
field-level mean:     35.91 us
```

The 10,000-actor standard benchmark remained essentially unchanged after this correction-path optimization, so the correction improvement did not come at the expense of the common read/report path.

The benchmark uses `tracemalloc` for Python allocations, not total process RSS. It measures the Python implementation directly and should not be presented as Unity or Unreal benchmark evidence.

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

## HTTP transport benchmark

The Unity prototype currently uses a local HTTP development transport. That transport is benchmarked separately from the core so socket overhead is not confused with Ghost logic cost.

Run:

```bash
python benchmark/http_transport_benchmark.py
```

The benchmark reports two layers for 100, 1,000, and 10,000 actors:

- `inprocess_json_bridge`: JSON encode/decode + reference bridge + core, with no socket.
- `localhost_http_fresh_connection`: the same view command through the real loopback HTTP server with a fresh TCP connection for every request.

For each layer it records mean, median, p95, p99, and sequential requests/second. The HTTP case also records peak Python allocations during the timed loop.

This is telemetry, not a pass/fail performance gate. The fresh-connection HTTP mode is intentionally conservative and describes the current prototype transport. It is not evidence for a final shipping transport.
