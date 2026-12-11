import pytest

from benchmark.http_transport_benchmark import (
    _percentile,
    benchmark_http,
    benchmark_inprocess,
    build_world,
    run_benchmark,
)


def test_http_transport_benchmark_tiny_run_preserves_semantics():
    result = run_benchmark(actor_counts=(3,), requests=3)

    assert result["benchmark"] == "ghost_http_transport_v1"
    row = result["rows"][0]
    assert row["actors"] == 3
    assert row["inprocess"]["requests"] == 3
    assert row["http"]["requests"] == 3
    assert row["inprocess"]["median_us"] > 0
    assert row["http"]["median_us"] > 0
    assert row["http"]["peak_python_alloc_bytes"] > 0
    assert row["http_over_inprocess_median_ratio"] > 0


def test_build_world_rejects_invalid_actor_count():
    with pytest.raises(ValueError, match="actor_count"):
        build_world(0)


def test_run_benchmark_rejects_invalid_request_count():
    with pytest.raises(ValueError, match="requests"):
        run_benchmark(actor_counts=(1,), requests=0)


def test_percentile_rejects_empty_input():
    with pytest.raises(ValueError, match="must not be empty"):
        _percentile([], 0.95)


def test_direct_benchmark_functions_return_named_modes():
    bridge = build_world(2)

    inprocess = benchmark_inprocess(bridge, 1)
    http = benchmark_http(bridge, 1)

    assert inprocess["mode"] == "inprocess_json_bridge"
    assert http["mode"] == "localhost_http_fresh_connection"
