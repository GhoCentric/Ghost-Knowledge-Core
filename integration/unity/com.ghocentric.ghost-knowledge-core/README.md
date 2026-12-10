# Ghost Knowledge Core Unity Adapter

This is the first Unity-side prototype for the Ghost Knowledge Core integration contract.

## Game-facing flow

```csharp
await ghost.FactAsync(...);
await ghost.ObserveAsync(...);
await ghost.ReportCurrentFactAsync(...);
await ghost.ViewAsync(...);
```

The common fact-reporting flow does not require game code to track `obs_000001`.

## Local prototype

Start the development bridge from the Ghost Knowledge Core repo:

```bash
python integration/http_bridge.py
```

The default endpoint is:

```text
http://127.0.0.1:8765/command
```

Import this folder into a Unity 6 project as a local package, then import the `Plaza Witness` sample.

## Boundary

The HTTP/Python transport is for integration testing and prototypes.

It is not being claimed as the final shipping architecture. `GhostKnowledgeClient` depends only on `IGhostTransport`, so a future native or in-process transport can replace HTTP without changing gameplay code.
