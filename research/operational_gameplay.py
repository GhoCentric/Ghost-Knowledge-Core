"""Deterministic host workload and measurement; no engine modifications."""
import hashlib
import json
import math
import statistics
import time
import tracemalloc
from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    name: str
    population: int
    frames: int
    queries: int
    incidents: int
    checkpoint_every: int
    hotspot: bool = False


PROFILES = (
    Profile("distributed_100", 100, 120, 1, 1, 60),
    Profile("distributed_1000", 1000, 120, 10, 1, 60),
    Profile("distributed_10000", 10000, 60, 100, 10, 30),
    Profile("long_session_1000", 1000, 600, 10, 4, 150),
    Profile("dispatch_hotspot_1000", 1000, 180, 3, 2, 60, True),
)
FRAME_ALLOCATION_NS = 1_000_000
FRAME_TOTAL_NS = 16_666_667
SAVE_REFERENCE_NS = 100_000_000


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(value):
    return hashlib.sha256(encode(value)).hexdigest()


def normalized(snapshot):
    return dict(snapshot, snapshot_version=0)


def timing(samples, budget):
    """Nearest-rank p95 and exact count above a declared reference."""
    ordered = sorted(samples)
    return dict(samples=len(ordered), median_ns=statistics.median(ordered),
                p95_ns=ordered[math.ceil(len(ordered)*0.95)-1], max_ns=ordered[-1],
                above_reference=sum(x > budget for x in ordered), reference_ns=budget)


def route(p, i):
    if p.hotspot:
        return (2 + i % (p.population-2), 0, 1)
    a = (i*7) % p.population
    return (a, (a+1) % p.population, (a+2) % p.population)


def query_actor(p, frame, j):
    if p.hotspot:
        return j % 2
    return (frame*p.queries+j) % p.population


def actor(i):
    return f"npc_{i:05d}"


def run(world_class, p, *, memory=False):
    """One complete run. Profiling pass has tracing only, never used for timing."""
    if memory:
        tracemalloc.start()
    try:
        return _run(world_class, p, memory)
    finally:
        if memory:
            tracemalloc.stop()


def _run(world_class, p, memory):
    start = time.perf_counter_ns()
    w = world_class()
    w.fact("incident", subject="courier", predicate="location", value="vault",
           metadata={"host_secret": "unknown_to_npcs"})
    for i in range(p.population):
        w.observe(actor(i), "incident", details={"initial": i})
    build_ns = time.perf_counter_ns()-start
    resident = []
    frames = []
    wall_frames = []
    checkpoints = []
    semantics = []
    trace = hashlib.sha256()
    # Expected latest incident at each participant, built independently of engine state.
    latest = {}
    reports = 0
    observations = p.population
    retries = 0
    serial = 0

    def checkpoint(frame, w):
        start = time.perf_counter_ns()
        s = w.snapshot()
        data = encode(s)
        save_ns = time.perf_counter_ns()-start
        start = time.perf_counter_ns()
        decoded = json.loads(data)
        fresh = world_class.restore(decoded)
        restore_ns = time.perf_counter_ns()-start
        assert encode(fresh.snapshot()) == data
        assert len(s["records"]) == observations + reports
        assert s["obs_counter"] == observations and s["report_counter"] == reports
        assert len(s["actor_records"]) == p.population
        sizes = [len(ids) for ids in s["actor_records"].values()]
        semantics.append(dict(frame=frame, state_sha256=fingerprint(normalized(s)),
                              observations=observations, reports=reports, records=len(s["records"]),
                              max_actor_records=max(sizes), retries=retries, facts=len(s["facts"])))
        checkpoints.append(dict(frame=frame, save_encode_ns=save_ns,
                                decode_restore_ns=restore_ns, snapshot_bytes=len(data)))
        return fresh

    def sample_memory(frame):
        if memory:
            current, peak = tracemalloc.get_traced_memory()
            resident.append(dict(frame=frame, stage="before_restart" if len(resident)%2==0 else "after_restart", traced_live_bytes=current, traced_peak_bytes=peak))

    sample_memory(0)
    w = checkpoint(0, w)
    sample_memory(0)
    for frame in range(1, p.frames+1):
        start = time.perf_counter_ns()
        core_ns = 0

        def call(fn, *args, **kwargs):
            nonlocal core_ns
            t = time.perf_counter_ns()
            result = fn(*args, **kwargs)
            core_ns += time.perf_counter_ns()-t
            return result

        for _ in range(p.incidents):
            a, b, c = map(actor, route(p, serial))
            token = serial
            payload = {"event": token, "zone": "hall", "evidence": [{"verified": True, "score": 1.0}]}
            source = call(w.observe, a, "incident", details=payload)
            observations += 1
            heard = call(w.report, a, b, source)
            reports += 1
            assert call(w.report, a, b, source) == heard
            retries += 1
            relay = call(w.report, b, c, heard, details={"event":token, "zone":"hall"})
            reports += 1
            if token % 2:
                corrected = call(w.observe, b, "incident", details={"event":token,"zone":"stairs"},
                                      supersedes=[heard])
                remaining = None
            else:
                corrected = call(w.observe, b, "incident", details={"zone":"stairs"},
                                      supersedes_fields={heard:["zone"]})
                remaining = {"event":token,"evidence":payload["evidence"]}
            observations += 1
            latest[a] = (source, payload)
            latest[b] = (corrected, {"event":token,"zone":"stairs"} if token % 2 else {"zone":"stairs"})
            latest[c] = (relay, {"event":token,"zone":"hall"})
            # Gameplay checks: listener can correct locally; relay is not silently rewritten.
            view = call(w.view, b, current_only=True)
            visible = {item["id"]:item["details"] for item in view.items}
            old = visible.get(heard)
            assert old == remaining and visible[corrected] == latest[b][1]
            assert call(view.has,"zone","stairs")
            relay_view = call(w.view, c,current_only=True)
            assert call(relay_view.has,"event",token)
            assert {item["id"]:item["details"] for item in relay_view.items}[relay] == latest[c][1]
            trace.update(encode([token,source,heard,relay,corrected,old]))
            serial += 1
        for j in range(p.queries):
            i = query_actor(p, frame, j)
            who = actor(i)
            view = call(w.view, who,current_only=True)
            assert call(view.has,"initial",i) and not call(view.has,"host_secret")
            if who in latest:
                rid, expected = latest[who]
                assert any([item["id"]==rid and item["details"]==expected for item in view.items])
            trace.update(encode([frame,who,view.items]))
        wall_frames.append(time.perf_counter_ns()-start)
        frames.append(core_ns)
        if frame % p.checkpoint_every==0:
            sample_memory(frame)
            w = checkpoint(frame,w)
            sample_memory(frame)
    assert serial == p.frames*p.incidents
    return dict(profile=p.name, semantic=dict(checkpoints=semantics, frame_trace_sha256=trace.hexdigest(),
                        incidents=serial, queries=p.frames*p.queries, extra_gameplay_views=serial*2,
                        retry_calls=retries, runtime_write_calls=serial*5),
                telemetry=dict(build_ns=build_ns, frames_ns=frames, wall_frames_ns=wall_frames, checkpoints=checkpoints,
                               budget_1ms=timing(frames,FRAME_ALLOCATION_NS),
                               budget_60hz=timing(frames,FRAME_TOTAL_NS),
                               save=timing([x["save_encode_ns"] for x in checkpoints],SAVE_REFERENCE_NS),
                               restore=timing([x["decode_restore_ns"] for x in checkpoints],SAVE_REFERENCE_NS)),
                memory=resident)
