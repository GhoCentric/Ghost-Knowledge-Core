# Operational gameplay qualification v1
Research-only, frozen V5 and protected core. Compare the current protected baseline and standalone restrict-first V5 on the same deterministic host workload. Also run actual tag v0.0.12 once per profile as historical timing/semantic context; it has global rather than actor-local correction index construction, so do not attribute all release-to-V5 differences to V5 integrity repairs.

| Profile | NPCs | Emulated frames | Scheduled queries/frame | Incidents/frame | Restart interval |
|---|---:|---:|---:|---:|---:|
| distributed_100 | 100 | 120 | 1 | 1 | 60 |
| distributed_1000 | 1000 | 120 | 10 | 1 | 60 |
| distributed_10000 | 10000 | 60 | 100 | 10 | 30 |
| long_session_1000 | 1000 | 600 | 10 | 4 | 150 |
| dispatch_hotspot_1000 | 1000 | 180 | 3 | 2 | 60 |

Each incident generates two observations, two reports, one exact retry, two additional gameplay views and alternating whole/partial local corrections. The recipient's correction must not rewrite another recipient's previous report. Scheduled queries assert initial knowledge, absence of private host metadata, and latest expected local observation/report. Record counts, IDs, views, normalized snapshots, restarts, and the trace digest must agree in every run; only snapshot version is normalized. This tests one shared supported policy domain, not all possible operations. The workload is deterministic and accelerated; 600 frames are not a real 50-hour session.

Two primary timing passes in reversed order, one separate traced memory pass for each primary implementation. Historical release gets one timing pass only. Frame timings sum the actual API calls (including the timer's own overhead), excluding hashing and snapshot/restore; wall-frame timing including the host harness is recorded separately. Save/restore separately includes JSON encoding/decoding, but not disk I/O. Memory samples are Python tracemalloc live and cumulative peak allocations including the test harness, before/after restart; not engine-only memory or process RSS. Serialized bytes are exact JSON payload sizes. No pruning, no GC modification, no random scheduling, no sleep or game-engine rendering. Timing is telemetry, not proof of a C# or Unity frame budget.

Provisional sensitivity references: 1 ms per emulated frame for Ghost (illustrative sub-budget), 16.667 ms whole 60 Hz frame, and 100 ms each for in-memory save and restore. Report nearest-rank p95, max and count above each applicable reference. A miss is a finding, not a failed correctness test or an authorized release blocker by itself. No timing winner gate. These assumptions are not negotiated commercial SLAs. Any bottleneck should be investigated with a concrete workload before optimization. The two primary timing passes and separate memory pass must reproduce semantics exactly; the raw timing data are intentionally non-deterministic.

No production promotion, independent review still pending. Genuine legacy fixtures and an operator migration workflow remain unresolved from the previous checkpoint.
