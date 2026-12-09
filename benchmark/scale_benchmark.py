from __future__ import annotations

from pathlib import Path
import argparse
import gc
import json
import statistics
import sys
import time
import tracemalloc

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_knowledge import KnowledgeWorld


DEFAULT_SCALES = (100, 1000, 10000)


def median_us(samples: list[int]) -> float:
    return statistics.median(samples) / 1_000.0


def timed_ns(fn, repeats: int = 9) -> list[int]:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append(time.perf_counter_ns() - start)
    return samples


def build_world(actor_count: int) -> tuple[KnowledgeWorld, str]:
    world = KnowledgeWorld()
    world.fact(
        "incident_001",
        subject="suspect",
        predicate="seen_at",
        value="plaza",
    )

    for index in range(actor_count):
        actor = f"npc_{index:05d}"
        world.observe(
            actor,
            "incident_001",
            details={
                "shirt": "blue" if index % 2 == 0 else "gray",
                "zone": index % 16,
            },
        )

    source_actor = "npc_00000"
    source_id = world.view(source_actor).items[0]["id"]

    previous_actor = source_actor
    previous_record = source_id
    relay_count = min(actor_count - 1, 100)
    for index in range(1, relay_count + 1):
        listener = f"relay_{index:05d}"
        previous_record = world.report(previous_actor, listener, previous_record)
        previous_actor = listener

    return world, previous_record


def benchmark_scale(actor_count: int) -> dict:
    gc.collect()
    tracemalloc.start()

    build_start = time.perf_counter_ns()
    world, relay_leaf = build_world(actor_count)
    build_ns = time.perf_counter_ns() - build_start

    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    last_actor = f"npc_{actor_count - 1:05d}"
    view_samples = timed_ns(lambda: world.view(last_actor), repeats=21)
    truth_samples = timed_ns(lambda: world.truth("incident_001"), repeats=21)

    timing_source = world.observe(
        "timing_source",
        "incident_001",
        details={"marker": "timing", "zone": 0},
    )
    report_counter = 0

    def report_once():
        nonlocal report_counter
        report_counter += 1
        world.report(
            "timing_source",
            f"timing_listener_{report_counter:03d}",
            timing_source,
        )

    report_samples = timed_ns(report_once, repeats=21)

    snapshot_start = time.perf_counter_ns()
    snapshot = world.snapshot()
    snapshot_ns = time.perf_counter_ns() - snapshot_start

    encoded = json.dumps(
        snapshot,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")

    restore_start = time.perf_counter_ns()
    restored = KnowledgeWorld.restore(snapshot)
    restore_ns = time.perf_counter_ns() - restore_start

    assert restored.snapshot() == snapshot
    assert restored.view(last_actor).as_dict() == world.view(last_actor).as_dict()
    assert relay_leaf in snapshot["records"]

    return {
        "actors": actor_count,
        "records": len(snapshot["records"]),
        "build_ms": build_ns / 1_000_000.0,
        "view_median_us": median_us(view_samples),
        "truth_median_us": median_us(truth_samples),
        "report_median_us": median_us(report_samples),
        "snapshot_ms": snapshot_ns / 1_000_000.0,
        "restore_ms": restore_ns / 1_000_000.0,
        "snapshot_bytes": len(encoded),
        "python_current_bytes_after_build": current_bytes,
        "python_peak_bytes_during_build": peak_bytes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deterministic Ghost Knowledge Core scale benchmark."
    )
    parser.add_argument(
        "--scales",
        nargs="+",
        type=int,
        default=list(DEFAULT_SCALES),
        help="Actor counts to benchmark. Default: 100 1000 10000",
    )
    args = parser.parse_args()

    for scale in args.scales:
        if scale < 2:
            raise SystemExit("every scale must be at least 2")

    results = []
    for scale in args.scales:
        print(f"RUNNING_ACTORS={scale}", flush=True)
        result = benchmark_scale(scale)
        results.append(result)
        print(
            "RESULT "
            f"actors={result['actors']} "
            f"records={result['records']} "
            f"build_ms={result['build_ms']:.3f} "
            f"view_median_us={result['view_median_us']:.3f} "
            f"report_median_us={result['report_median_us']:.3f} "
            f"snapshot_ms={result['snapshot_ms']:.3f} "
            f"restore_ms={result['restore_ms']:.3f} "
            f"snapshot_bytes={result['snapshot_bytes']} "
            f"peak_python_bytes={result['python_peak_bytes_during_build']}",
            flush=True,
        )

    print("BENCHMARK_JSON_BEGIN")
    print(json.dumps(
        {
            "benchmark": "ghost_knowledge_core_scale_v1",
            "notes": {
                "timing": "perf_counter_ns; medians for hot single-operation timing",
                "memory": "tracemalloc Python allocations, not total process RSS",
                "snapshot_bytes": "compact JSON encoding of public snapshot",
                "randomness": "none",
            },
            "results": results,
        },
        sort_keys=True,
        indent=2,
    ))
    print("BENCHMARK_JSON_END")
    print("SCALE_BENCHMARK=PASS")


if __name__ == "__main__":
    main()
