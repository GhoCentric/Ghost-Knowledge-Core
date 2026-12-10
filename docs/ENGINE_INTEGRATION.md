# Engine integration boundary

Ghost Knowledge Core should not require a game to replace its AI.

The intended boundary is:

```text
game perception / game event
          |
          v
    Ghost Knowledge Core
    who knows what
          |
          v
existing game behavior
```

## Why the first bridge is engine-neutral

The core is Python today, but a shipping game should not be forced to embed Python just to use the idea.

`integration/reference_bridge.py` is therefore a **reference contract**, not a claim that every engine should launch a Python subprocess in production.

Its purpose is to make the engine boundary concrete before writing native adapters.

Every command and response is ordinary JSON-safe data.

## Minimal flow

Register host truth:

```json
{"op":"fact","fact_id":"fight_001","subject":"player","predicate":"fought_at","value":"plaza"}
```

Give one witness only what the game says that witness perceived:

```json
{"op":"observe","actor":"witness_a","fact_id":"fight_001","details":{"shirt":"blue","face_seen":true}}
```

Move that information only when communication happened:

```json
{"op":"report","speaker":"witness_a","listener":"officer_a","source_id":"obs_000001"}
```

Ask what the officer knows:

```json
{"op":"view","actor":"officer_a","current_only":true}
```

Another officer gets nothing until the game explicitly routes information there.

## Reference JSON-lines process

For prototyping:

```bash
python integration/reference_bridge.py
```

It accepts one JSON command per line and returns one JSON response per line.

This is useful for contract testing and prototypes. It is **not** the final Unreal or Unity runtime integration.

## Host convenience without losing provenance

The low-level `report` operation still uses an exact `source_id`. That is intentional: provenance should identify the exact record that traveled.

Game code should not have to manually manage strings such as `obs_000001` for the common case, though.

The reference bridge therefore also exposes two host-only convenience operations:

```text
records_for_fact(actor, fact_id)
report_current_fact(speaker, listener, fact_id)
```

`records_for_fact` returns every currently valid record fragment the actor holds for that fact, including the exact record ids underneath.

`report_current_fact` sends all of those current fragments. It does **not** guess a "latest" record, merge conflicting accounts, decide which account is believable, or automatically correct stale knowledge already held by the listener.

Explicit correction delivery still uses the low-level correction/supersession operations.

## Native adapter target

A native adapter only needs to map engine values to:

```text
fact
observe
report
view
snapshot / restore
truth (host-only)
```

The engine keeps authority over perception, behavior, police decisions, navigation, dialogue, combat, timing, and networking.

## Unity prototype

The first Unity adapter lives at:

```text
integration/unity/com.ghocentric.ghost-knowledge-core
```

It uses a Unity Package Manager layout and keeps transport separate from the gameplay-facing client.

The prototype uses Unity's Newtonsoft JSON package because Ghost observation/report payloads are dictionary-shaped and should not be flattened just to fit `JsonUtility`.

For local integration testing, `integration/http_bridge.py` exposes the verified reference bridge at:

```text
http://127.0.0.1:8765/command
```

This HTTP path is a development transport, not a final shipping-runtime claim.

## What still needs proof

This reference bridge proves the integration boundary can stay small.

It does **not** yet prove native Unity/Unreal integration time, Blueprint ergonomics, C#/C++ performance, or shipping-platform compatibility.
