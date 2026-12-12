import json

import pytest

from ghost_knowledge import KnowledgeError
from research.split_cost_validation import (
    CORRUPTIONS,
    build_result,
    build_valid_world,
    cost_probe,
    detection_matrix,
    light_restore,
    runtime_independence_probe,
)
from research.split_cost_validation_experiment import main


def test_light_restore_accepts_valid_current_snapshot():
    snapshot = build_valid_world(3).snapshot()
    restored = light_restore(snapshot)
    assert restored.view("officer_0000", current_only=True).has("shirt", "blue")


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {},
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
        {
            "snapshot_version": 3,
            "facts": {},
            "records": {},
            "actor_records": {},
            "obs_counter": 0,
            "report_counter": 0,
        },
    ],
)
def test_light_restore_rejects_outer_contract_errors(bad):
    with pytest.raises(KnowledgeError):
        light_restore(bad)


def test_all_injected_faults_are_strictly_detected_after_light_acceptance():
    rows = detection_matrix()
    assert len(rows) == len(CORRUPTIONS) == 10
    assert all(not row["light_detected"] for row in rows)
    assert all(row["strict_detected"] for row in rows)


def test_normal_runtime_path_does_not_require_strict_restore_validator():
    result = runtime_independence_probe()
    assert result["fact_observe_report_view_snapshot_without_strict_validator"] is True


def test_cost_probe_shape():
    result = cost_probe(2, repetitions=3)
    assert result["actor_count"] == 2
    assert result["repetitions"] == 3
    assert result["light_restore_median_ns"] > 0
    assert result["strict_verify_median_ns"] > 0
    assert result["combined_median_ns"] > 0
    assert result["strict_over_light_ratio"] is not None


def test_build_result_and_cli(capsys):
    result = build_result()
    assert result["winner"] == "NONE"
    assert result["detection"]["light_detected"] == 0
    assert result["detection"]["strict_detected_after_light_acceptance"] == 10

    main()
    parsed = json.loads(capsys.readouterr().out)
    assert parsed["experiment"] == "ghost_split_cost_validation_v1"


def test_detection_matrix_covers_light_rejection_branch(monkeypatch):
    import research.split_cost_validation as module

    monkeypatch.setattr(
        module,
        "CORRUPTIONS",
        (("synthetic_light_reject", lambda snapshot: None),),
    )

    def reject(snapshot):
        raise KnowledgeError("synthetic shallow rejection")

    monkeypatch.setattr(module, "light_restore", reject)

    rows = module.detection_matrix()
    assert rows == [
        {
            "fault": "synthetic_light_reject",
            "light_detected": True,
            "strict_detected": False,
        }
    ]


def test_runtime_tripwire_branch_fires_if_snapshot_enters_strict_validator(monkeypatch):
    import research.split_cost_validation as module

    original_snapshot = module.KnowledgeWorld.snapshot

    def bad_snapshot(self):
        self._validate_restored_state()
        return original_snapshot(self)

    monkeypatch.setattr(module.KnowledgeWorld, "snapshot", bad_snapshot)

    with pytest.raises(
        AssertionError,
        match="strict validator entered normal runtime path",
    ):
        module.runtime_independence_probe()


def test_experiment_dunder_main_path(capsys):
    import runpy

    runpy.run_module(
        "research.split_cost_validation_experiment",
        run_name="__main__",
    )

    parsed = json.loads(capsys.readouterr().out)
    assert parsed["experiment"] == "ghost_split_cost_validation_v1"
