from __future__ import annotations

from contextlib import contextmanager
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import statistics
import sys
import threading
import time
import tracemalloc
from typing import Any, Iterator

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from integration.http_bridge import handle_command_bytes, make_handler
from integration.reference_bridge import ReferenceBridge


VIEW_BODY = json.dumps(
    {
        "op": "view",
        "actor": "target",
        "current_only": True,
    },
    separators=(",", ":"),
).encode("utf-8")


def _percentile(values: list[float], fraction: float) -> float:
    if not values:
        raise ValueError("values must not be empty")
    ordered = sorted(values)
    index = round((len(ordered) - 1) * fraction)
    return ordered[index]


def _summary(samples_ns: list[int], elapsed_ns: int) -> dict[str, float | int]:
    samples_us = [sample / 1_000 for sample in samples_ns]
    elapsed_s = elapsed_ns / 1_000_000_000
    return {
        "requests": len(samples_ns),
        "mean_us": round(statistics.fmean(samples_us), 3),
        "median_us": round(statistics.median(samples_us), 3),
        "p95_us": round(_percentile(samples_us, 0.95), 3),
        "p99_us": round(_percentile(samples_us, 0.99), 3),
        "throughput_rps": round(len(samples_ns) / elapsed_s, 3),
    }


def build_world(actor_count: int) -> ReferenceBridge:
    if actor_count < 1:
        raise ValueError("actor_count must be >= 1")

    bridge = ReferenceBridge()
    bridge.dispatch(
        {
            "op": "fact",
            "fact_id": "bench_fact",
            "subject": "player",
            "predicate": "seen_at",
            "value": "plaza",
        }
    )
    bridge.dispatch(
        {
            "op": "observe",
            "actor": "target",
            "fact_id": "bench_fact",
            "details": {"shirt": "gray", "face_seen": True},
        }
    )

    for index in range(actor_count - 1):
        bridge.dispatch(
            {
                "op": "observe",
                "actor": f"actor_{index:05d}",
                "fact_id": "bench_fact",
                "details": {"marker": index},
            }
        )

    return bridge


@contextmanager
def running_server(bridge: ReferenceBridge) -> Iterator[tuple[str, int]]:
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(bridge))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    try:
        host, port = server.server_address
        yield host, port
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        if thread.is_alive():
            raise RuntimeError("HTTP benchmark server did not stop")


def _check_view_payload(payload: bytes) -> None:
    decoded = json.loads(payload)
    if decoded["ok"] is not True:
        raise RuntimeError(f"benchmark command failed: {decoded}")
    items = decoded["result"]["items"]
    if len(items) != 1:
        raise RuntimeError(f"unexpected target view: {decoded}")
    if items[0]["details"] != {"face_seen": True, "shirt": "gray"}:
        raise RuntimeError(f"unexpected target details: {decoded}")


def benchmark_inprocess(
    bridge: ReferenceBridge,
    requests: int,
) -> dict[str, float | int]:
    for _ in range(20):
        status, payload = handle_command_bytes(bridge, VIEW_BODY)
        if status != 200:
            raise RuntimeError(f"in-process warmup failed: {status}")
        _check_view_payload(payload)

    samples: list[int] = []
    started = time.perf_counter_ns()
    for _ in range(requests):
        one_start = time.perf_counter_ns()
        status, payload = handle_command_bytes(bridge, VIEW_BODY)
        one_end = time.perf_counter_ns()
        if status != 200:
            raise RuntimeError(f"in-process request failed: {status}")
        _check_view_payload(payload)
        samples.append(one_end - one_start)
    ended = time.perf_counter_ns()

    result = _summary(samples, ended - started)
    result["mode"] = "inprocess_json_bridge"
    return result


def _one_fresh_http_request(host: str, port: int) -> bytes:
    connection = HTTPConnection(host, port, timeout=5)
    try:
        connection.request(
            "POST",
            "/command",
            body=VIEW_BODY,
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        payload = response.read()
        if response.status != 200:
            raise RuntimeError(
                f"HTTP request failed: status={response.status} payload={payload!r}"
            )
        return payload
    finally:
        connection.close()


def benchmark_http(
    bridge: ReferenceBridge,
    requests: int,
) -> dict[str, float | int]:
    with running_server(bridge) as (host, port):
        for _ in range(10):
            _check_view_payload(_one_fresh_http_request(host, port))

        tracemalloc.start()
        samples: list[int] = []
        started = time.perf_counter_ns()
        for _ in range(requests):
            one_start = time.perf_counter_ns()
            payload = _one_fresh_http_request(host, port)
            one_end = time.perf_counter_ns()
            _check_view_payload(payload)
            samples.append(one_end - one_start)
        ended = time.perf_counter_ns()
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    result = _summary(samples, ended - started)
    result["mode"] = "localhost_http_fresh_connection"
    result["peak_python_alloc_bytes"] = peak_bytes
    return result


def run_benchmark(
    actor_counts: tuple[int, ...] = (100, 1_000, 10_000),
    requests: int = 250,
) -> dict[str, Any]:
    if requests < 1:
        raise ValueError("requests must be >= 1")

    rows: list[dict[str, Any]] = []
    for actor_count in actor_counts:
        bridge = build_world(actor_count)

        inprocess = benchmark_inprocess(bridge, requests)
        http = benchmark_http(bridge, requests)

        rows.append(
            {
                "actors": actor_count,
                "inprocess": inprocess,
                "http": http,
                "http_over_inprocess_median_ratio": round(
                    float(http["median_us"]) / float(inprocess["median_us"]),
                    3,
                ),
            }
        )

    return {
        "benchmark": "ghost_http_transport_v1",
        "method": {
            "requests_per_case": requests,
            "http_connection": "fresh TCP connection per request",
            "host": "127.0.0.1 loopback",
            "timing": "time.perf_counter_ns",
            "memory": "tracemalloc peak during HTTP timed loop",
            "thresholds": "none; telemetry only",
        },
        "rows": rows,
    }


def main() -> None:
    result = run_benchmark()
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
