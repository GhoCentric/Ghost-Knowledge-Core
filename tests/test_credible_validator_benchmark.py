import json

import pytest

import research.credible_validator_benchmark as benchmark
from research.credible_validator_benchmark import (
    CredibleValidationError,
    MUTATIONS,
    build_result,
    build_rich_snapshot,
    credible_validate,
    detection_matrix,
    false_positive_matrix,
    latency_probe,
    valid_corpus,
    validator_metrics,
)
from research.credible_validator_benchmark_experiment import main


def test_credible_validator_accepts_all_valid_corpus():
    corpus = valid_corpus()
    assert len(corpus) == 7
    for snapshot in corpus:
        credible_validate(snapshot)


def test_mutation_corpus_is_large_deterministic_and_unique():
    names = [name for name, _, _ in MUTATIONS]
    assert len(MUTATIONS) >= 40
    assert len(names) == len(set(names))


def test_detection_matrix_executes_every_mutation():
    rows = detection_matrix()
    assert len(rows) == len(MUTATIONS)
    assert {row["fault"] for row in rows} == {name for name, _, _ in MUTATIONS}
    assert all(isinstance(row["basic_detected"], bool) for row in rows)
    assert all(isinstance(row["credible_detected"], bool) for row in rows)
    assert all(isinstance(row["ghost_detected"], bool) for row in rows)


def test_false_positive_matrix_has_no_valid_rejections():
    result = false_positive_matrix()
    assert result["basic_false_positives"] == 0
    assert result["credible_false_positives"] == 0
    assert result["ghost_false_positives"] == 0


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {},
        {
            "snapshot_version": 999,
            "facts": {},
            "records": {},
            "actor_records": {},
            "obs_counter": 0,
            "report_counter": 0,
        },
        {
            "snapshot_version": 4,
            "facts": [],
            "records": {},
            "actor_records": {},
            "obs_counter": 0,
            "report_counter": 0,
        },
        {
            "snapshot_version": 4,
            "facts": {},
            "records": [],
            "actor_records": {},
            "obs_counter": 0,
            "report_counter": 0,
        },
        {
            "snapshot_version": 4,
            "facts": {},
            "records": {},
            "actor_records": [],
            "obs_counter": 0,
            "report_counter": 0,
        },
        {
            "snapshot_version": 4,
            "facts": {},
            "records": {},
            "actor_records": {},
            "obs_counter": -1,
            "report_counter": 0,
        },
        {
            "snapshot_version": 4,
            "facts": {},
            "records": {},
            "actor_records": {},
            "obs_counter": 0,
            "report_counter": -1,
        },
    ],
)
def test_credible_outer_contract_rejections(bad):
    with pytest.raises(CredibleValidationError):
        credible_validate(bad)


def test_metrics_and_latency_shapes():
    metrics = validator_metrics()
    assert set(metrics) == {"basic", "credible", "ghost_strict"}
    for row in metrics.values():
        assert row["ast_statements"] > 0
        assert row["decision_nodes"] >= 0
        assert row["nonblank_noncomment_lines"] > 0

    latency = latency_probe(2, repetitions=3)
    assert latency["actor_count"] == 2
    assert latency["basic_median_ns"] > 0
    assert latency["credible_median_ns"] > 0
    assert latency["ghost_strict_median_ns"] > 0


def test_build_result_has_no_forced_winner():
    result = build_result()
    assert result["winner"] == "NONE"
    assert result["fault_count"] == len(MUTATIONS)
    assert result["false_positives"]["credible_false_positives"] == 0
    assert result["false_positives"]["ghost_false_positives"] == 0


def test_cli(capsys):
    main()
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["experiment"] == "credible_validator_adversarial_benchmark_v1"


def test_private_detection_helpers_cover_accept_and_reject(monkeypatch):
    valid = build_rich_snapshot()

    assert benchmark._basic_detects(valid) is False
    assert benchmark._credible_detects(valid) is False
    assert benchmark._ghost_detects(valid) is False

    def reject_basic(snapshot):
        raise benchmark.KnowledgeError("x")

    def reject_credible(snapshot):
        raise benchmark.CredibleValidationError("x")

    def reject_ghost(world):
        raise benchmark.KnowledgeError("x")

    monkeypatch.setattr(benchmark, "light_restore", reject_basic)
    assert benchmark._basic_detects(valid) is True
    monkeypatch.undo()

    monkeypatch.setattr(benchmark, "credible_validate", reject_credible)
    assert benchmark._credible_detects(valid) is True
    monkeypatch.undo()

    monkeypatch.setattr(benchmark, "strict_verify", reject_ghost)
    assert benchmark._ghost_detects(valid) is True


def test_cycle_fixture_independent_construction():
    from copy import deepcopy

    base = build_rich_snapshot()
    records = base["records"]
    first, = [rid for rid, r in records.items() if r["actor"] == "cycle_first"]
    second, = [rid for rid, r in records.items() if r["actor"] == "cycle_second"]
    origin = records[first]["source_record"]
    assert records[origin]["kind"] == "observation"
    assert records[second]["source_record"] == first
    assert records[first]["details"] == records[second]["details"] == records[origin]["details"]
    assert len({records[r]["actor"] for r in (origin, first, second)}) == 3
    assert records[first]["fact_ref"] == records[second]["fact_ref"]
    bad = deepcopy(base)
    benchmark.m_provenance_cycle(bad)
    assert bad["records"][first]["source_record"] == second
    assert bad["records"][first]["source_actor"] == records[second]["actor"]
    assert bad["records"][second]["source_record"] == first
    repaired = deepcopy(bad)
    for key in ("source_record", "source_actor"):
        repaired["records"][first][key] = records[first][key]
    assert repaired == base


def test_all_mutations_change_state_deterministically():
    from copy import deepcopy

    base = build_rich_snapshot()
    for name, _, mutate in MUTATIONS:
        a, b = deepcopy(base), deepcopy(base)
        mutate(a)
        mutate(b)
        # repr preserves insertion order and permits NaN/Infinity fault fixtures.
        assert repr(a) != repr(base), name
        assert repr(a) == repr(b), name
    assert base == build_rich_snapshot()


@pytest.mark.parametrize("value", [None, "", 17])
def test_coverage_invalid_id(value):
    with pytest.raises(CredibleValidationError, match="invalid id"):
        benchmark._require_id(value)


def test_coverage_json_nested_values():
    benchmark._require_json([1.5, None, {"nested": [True, 2]}])
    with pytest.raises(CredibleValidationError, match="non-string key"):
        benchmark._require_json({1: "bad"})
    with pytest.raises(CredibleValidationError, match="non-json value"):
        benchmark._require_json(object())


@pytest.mark.parametrize("candidate,source,expected", [
    ({"x": {"a": 1}}, {"x": {"a": 1, "b": 2}}, True),
    ({"x": {"a": 1}}, {"x": 1}, False),
    ({"x": {"a": 1}}, {"x": {"a": 2}}, False),
    ({"x": 1}, {"x": 2}, False),
])
def test_coverage_nested_subset(candidate, source, expected):
    assert benchmark._subset(candidate, source) is expected


def test_coverage_missing_index_record():
    snap = build_rich_snapshot()
    snap["actor_records"]["witness"].append("missing")
    with pytest.raises(CredibleValidationError, match="actor index missing record"):
        credible_validate(snap)


def test_coverage_record_id_kind():
    snap = build_rich_snapshot()
    rid, = benchmark._ids(snap, kind="observation", actor="whole_actor", fact="incident")[-1:]
    assert all(r["source_record"] != rid and r["equivalent_to"] != rid
               and rid not in r["supersedes"] and rid not in r["supersedes_fields"]
               for r in snap["records"].values())
    record = snap["records"].pop(rid)
    snap["records"]["invalid_id"] = record
    ids = snap["actor_records"][record["actor"]]
    ids[ids.index(rid)] = "invalid_id"
    with pytest.raises(CredibleValidationError, match="record id kind"):
        credible_validate(snap)


@pytest.mark.parametrize("cycle", [True, False])
def test_coverage_ancestor_walk(cycle):
    snap = build_rich_snapshot()
    records = snap["records"]
    first, = [rid for rid, r in records.items() if r["actor"] == "cycle_first"]
    second, = [rid for rid, r in records.items() if r["actor"] == "cycle_second"]
    origin = records[first]["source_record"]
    # Examine a downstream report first, before its malformed ancestors.
    candidate = "rep_%06d" % (snap["report_counter"] + 1)
    from copy import deepcopy
    record = deepcopy(records[second])
    record.update(actor="coverage_listener", source_record=second,
                  source_actor=records[second]["actor"])
    snap["records"] = {candidate: record, **records}
    snap["actor_records"]["coverage_listener"] = [candidate]
    snap["report_counter"] += 1
    if cycle:
        records[first]["source_record"] = second
        records[first]["source_actor"] = records[second]["actor"]
        expected = "provenance cycle"
    else:
        records[origin]["source_record"] = "missing_ancestor"
        expected = "broken provenance"
    with pytest.raises(CredibleValidationError, match="^" + expected + "$"):
        credible_validate(snap)


def test_coverage_missing_fixture_helpers():
    with pytest.raises(AssertionError, match="partial fixture missing"):
        benchmark._existing_partial({"records": {}})
    with pytest.raises(AssertionError, match="whole fixture missing"):
        benchmark._existing_whole({"records": {}})


def test_coverage_module_entrypoint(capsys):
    import runpy
    import sys
    name = "research.credible_validator_benchmark_experiment"
    saved = sys.modules.pop(name, None)
    try:
        runpy.run_module(name, run_name="__main__")
    finally:
        if saved is not None:
            sys.modules[name] = saved
    assert json.loads(capsys.readouterr().out)["winner"] == "NONE"
