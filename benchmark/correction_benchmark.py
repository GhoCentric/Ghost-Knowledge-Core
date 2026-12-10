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


DEFAULT_SCALES = (100, 500, 1000)


def median_us(values: list[int]) -> float:
    return statistics.median(values) / 1_000.0


def timed_ns(fn, repeats: int = 21) -> list[int]:
    out = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        out.append(time.perf_counter_ns() - start)
    return out


def build_base_world(actor_count: int) -> tuple[KnowledgeWorld, list[str], list[str]]:
    world = KnowledgeWorld()
    world.fact(
        "incident_001",
        subject="suspect",
        predicate="described_as",
        value="unknown",
    )

    actors = []
    base_records = []
    for index in range(actor_count):
        actor = f"npc_{index:05d}"
        record = world.observe(
            actor,
            "incident_001",
            details={
                "shirt": "blue",
                "direction": "west",
            },
        )
        actors.append(actor)
        base_records.append(record)

    return world, actors, base_records


def run_whole_record(actor_count: int) -> dict:
    gc.collect()
    world, actors, base_records = build_base_world(actor_count)

    tracemalloc.start()
    start = time.perf_counter_ns()

    replacement_records = []
    for index, (actor, old_id) in enumerate(zip(actors, base_records)):
        replacement_records.append(
            world.observe(
                actor,
                "incident_001",
                details={
                    "shirt": "gray" if index % 2 == 0 else "black",
                    "direction": "east",
                },
                supersedes=[old_id],
            )
        )

    elapsed_ns = time.perf_counter_ns() - start
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    last_actor = actors[-1]
    view_samples = timed_ns(
        lambda: world.view(last_actor, current_only=True, include_status=True)
    )

    snapshot = world.snapshot()
    assert len(replacement_records) == actor_count
    assert world.view(last_actor, current_only=True).has("direction", "east")

    return {
        "mode": "whole",
        "actors": actor_count,
        "corrections": actor_count,
        "records": len(snapshot["records"]),
        "correction_total_ms": elapsed_ns / 1_000_000.0,
        "correction_mean_us": elapsed_ns / actor_count / 1_000.0,
        "current_view_median_us": median_us(view_samples),
        "python_current_bytes_during_corrections": current_bytes,
        "python_peak_bytes_during_corrections": peak_bytes,
    }


def run_field_level(actor_count: int) -> dict:
    gc.collect()
    world, actors, base_records = build_base_world(actor_count)

    tracemalloc.start()
    start = time.perf_counter_ns()

    replacement_records = []
    for index, (actor, old_id) in enumerate(zip(actors, base_records)):
        replacement_records.append(
            world.observe(
                actor,
                "incident_001",
                details={
                    "shirt": "gray" if index % 2 == 0 else "black",
                },
                supersedes_fields={old_id: ["shirt"]},
            )
        )

    elapsed_ns = time.perf_counter_ns() - start
    current_bytes, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    last_actor = actors[-1]
    view_samples = timed_ns(
        lambda: world.view(last_actor, current_only=True, include_status=True)
    )

    current = world.view(last_actor, current_only=True)
    snapshot = world.snapshot()
    assert len(replacement_records) == actor_count
    assert current.has("direction", "west")
    assert current.has("shirt", "black" if (actor_count - 1) % 2 else "gray")

    return {
        "mode": "field",
        "actors": actor_count,
        "corrections": actor_count,
        "records": len(snapshot["records"]),
        "correction_total_ms": elapsed_ns / 1_000_000.0,
        "correction_mean_us": elapsed_ns / actor_count / 1_000.0,
        "current_view_median_us": median_us(view_samples),
        "python_current_bytes_during_corrections": current_bytes,
        "python_peak_bytes_during_corrections": peak_bytes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Deterministic correction-heavy Ghost Knowledge Core benchmark."
    )
    parser.add_argument(
        "--scales",
        nargs="+",
        type=int,
        default=list(DEFAULT_SCALES),
        help="Actor/correction counts. Default: 100 500 1000",
    )
    args = parser.parse_args()

    for scale in args.scales:
        if scale < 1:
            raise SystemExit("every scale must be at least 1")

    results = []
    for scale in args.scales:
        for name, fn in (("whole", run_whole_record), ("field", run_field_level)):
            print(f"RUNNING mode={name} actors={scale}", flush=True)
            result = fn(scale)
            results.append(result)
            print(
                "RESULT "
                f"mode={result['mode']} "
                f"actors={result['actors']} "
                f"corrections={result['corrections']} "
                f"records={result['records']} "
                f"correction_total_ms={result['correction_total_ms']:.3f} "
                f"correction_mean_us={result['correction_mean_us']:.3f} "
                f"current_view_median_us={result['current_view_median_us']:.3f} "
                f"peak_python_bytes={result['python_peak_bytes_during_corrections']}",
                flush=True,
            )

    print("CORRECTION_BENCHMARK_JSON_BEGIN")
    print(json.dumps(
        {
            "benchmark": "ghost_knowledge_core_correction_heavy_v1",
            "notes": {
                "randomness": "none",
                "whole": "one whole-record correction per actor",
                "field": "one single-field correction per actor",
                "memory": "tracemalloc Python allocations during correction phase only",
                "scope": "standalone Python core; not Unity or Unreal evidence",
            },
            "results": results,
        },
        sort_keys=True,
        indent=2,
    ))
    print("CORRECTION_BENCHMARK_JSON_END")
    print("CORRECTION_BENCHMARK=PASS")


if __name__ == "__main__":
    main()
