from benchmark.correction_benchmark import run_field_level, run_whole_record


def test_whole_correction_benchmark_smoke():
    result = run_whole_record(3)

    assert result["mode"] == "whole"
    assert result["actors"] == 3
    assert result["corrections"] == 3
    assert result["records"] == 6
    assert result["correction_total_ms"] >= 0
    assert result["correction_mean_us"] >= 0
    assert result["current_view_median_us"] >= 0


def test_field_correction_benchmark_smoke():
    result = run_field_level(3)

    assert result["mode"] == "field"
    assert result["actors"] == 3
    assert result["corrections"] == 3
    assert result["records"] == 6
    assert result["correction_total_ms"] >= 0
    assert result["correction_mean_us"] >= 0
    assert result["current_view_median_us"] >= 0
