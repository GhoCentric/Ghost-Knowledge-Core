from __future__ import annotations

from copy import deepcopy
from time import perf_counter_ns
from typing import Any, Callable, Mapping

from ghost_knowledge import KnowledgeError, KnowledgeWorld


REQUIRED_KEYS = {
    "snapshot_version",
    "facts",
    "records",
    "actor_records",
    "obs_counter",
    "report_counter",
}


def light_restore(snapshot: Mapping[str, Any]) -> KnowledgeWorld:
    if not isinstance(snapshot, Mapping):
        raise KnowledgeError("snapshot must be a mapping")
    if set(snapshot) != REQUIRED_KEYS:
        raise KnowledgeError("snapshot keys")
    if snapshot["snapshot_version"] != KnowledgeWorld.SNAPSHOT_VERSION:
        raise KnowledgeError("snapshot version")
    if not isinstance(snapshot["facts"], Mapping):
        raise KnowledgeError("facts mapping")
    if not isinstance(snapshot["records"], Mapping):
        raise KnowledgeError("records mapping")
    if not isinstance(snapshot["actor_records"], Mapping):
        raise KnowledgeError("actor_records mapping")
    if not isinstance(snapshot["obs_counter"], int) or snapshot["obs_counter"] < 0:
        raise KnowledgeError("obs counter")
    if not isinstance(snapshot["report_counter"], int) or snapshot["report_counter"] < 0:
        raise KnowledgeError("report counter")

    world = KnowledgeWorld()
    world._facts = deepcopy(dict(snapshot["facts"]))
    world._records = deepcopy(dict(snapshot["records"]))
    world._actor_records = deepcopy(dict(snapshot["actor_records"]))
    world._obs_counter = snapshot["obs_counter"]
    world._report_counter = snapshot["report_counter"]
    return world


def strict_verify(world: KnowledgeWorld) -> None:
    world._validate_restored_state()


def build_valid_world(actor_count: int = 8) -> KnowledgeWorld:
    world = KnowledgeWorld()
    world.fact(
        "incident",
        subject="player",
        predicate="identity",
        value="suspect",
        metadata={"scene": "plaza"},
    )

    source = world.observe(
        "witness",
        "incident",
        details={"shirt": "blue", "direction": "west", "face": True},
    )
    dispatch = world.report("witness", "dispatch", source)

    for index in range(actor_count):
        actor = f"officer_{index:04d}"
        world.report(
            "dispatch",
            actor,
            dispatch,
            details={"shirt": "blue", "direction": "west"},
        )

    old = world.report(
        "dispatch",
        "officer_correction",
        dispatch,
        details={"shirt": "blue", "direction": "west"},
    )
    correction_source = world.observe(
        "dispatch",
        "incident",
        details={"shirt": "gray"},
    )
    world.report(
        "dispatch",
        "officer_correction",
        correction_source,
        details={"shirt": "gray"},
        supersedes_fields={old: ["shirt"]},
    )
    return world


def _first_report(snapshot: dict[str, Any]) -> str:
    return next(
        rid
        for rid, rec in snapshot["records"].items()
        if rec["kind"] == "report"
    )


def _first_observation(snapshot: dict[str, Any]) -> str:
    return next(
        rid
        for rid, rec in snapshot["records"].items()
        if rec["kind"] == "observation"
    )


def corrupt_actor_index(snapshot: dict[str, Any]) -> None:
    rid = _first_observation(snapshot)
    snapshot["actor_records"]["witness"].remove(rid)


def corrupt_report_source_actor(snapshot: dict[str, Any]) -> None:
    rid = _first_report(snapshot)
    snapshot["records"][rid]["source_actor"] = "wrong_actor"


def corrupt_report_fact_lineage(snapshot: dict[str, Any]) -> None:
    snapshot["facts"]["other"] = {
        "subject": "x",
        "predicate": "y",
        "value": "z",
        "metadata": {},
    }
    rid = _first_report(snapshot)
    snapshot["records"][rid]["fact_ref"] = "other"


def corrupt_report_payload(snapshot: dict[str, Any]) -> None:
    rid = _first_report(snapshot)
    snapshot["records"][rid]["details"]["invented"] = True


def corrupt_provenance_cycle(snapshot: dict[str, Any]) -> None:
    report = _first_report(snapshot)
    source = snapshot["records"][report]["source_record"]
    snapshot["records"][source]["kind"] = "report"
    snapshot["records"][source]["source_record"] = report
    snapshot["records"][source]["source_actor"] = snapshot["records"][report]["actor"]


def corrupt_cross_actor_supersession(snapshot: dict[str, Any]) -> None:
    obs = _first_observation(snapshot)
    report = _first_report(snapshot)
    snapshot["records"][report]["supersedes"] = [obs]


def corrupt_missing_field_target(snapshot: dict[str, Any]) -> None:
    report = _first_report(snapshot)
    snapshot["records"][report]["supersedes_fields"] = {
        "missing_record": ["shirt"]
    }


def corrupt_equivalent_payload(snapshot: dict[str, Any]) -> None:
    reports = [
        rid
        for rid, rec in snapshot["records"].items()
        if rec["kind"] == "report"
    ]
    target = reports[0]
    candidate = reports[1]
    snapshot["records"][candidate]["equivalent_to"] = target
    snapshot["records"][candidate]["details"] = {"shirt": "impossible"}


def corrupt_counter(snapshot: dict[str, Any]) -> None:
    snapshot["report_counter"] += 100


def corrupt_record_shape(snapshot: dict[str, Any]) -> None:
    rid = _first_report(snapshot)
    snapshot["records"][rid]["unexpected"] = "field"


CORRUPTIONS: tuple[tuple[str, Callable[[dict[str, Any]], None]], ...] = (
    ("actor_index_missing_record", corrupt_actor_index),
    ("report_source_actor_mismatch", corrupt_report_source_actor),
    ("report_fact_lineage_mismatch", corrupt_report_fact_lineage),
    ("report_payload_invention", corrupt_report_payload),
    ("provenance_cycle", corrupt_provenance_cycle),
    ("cross_actor_supersession", corrupt_cross_actor_supersession),
    ("missing_field_supersession_target", corrupt_missing_field_target),
    ("equivalent_payload_mismatch", corrupt_equivalent_payload),
    ("counter_mismatch", corrupt_counter),
    ("record_shape_extra_field", corrupt_record_shape),
)


def detection_matrix() -> list[dict[str, Any]]:
    base = build_valid_world().snapshot()
    rows: list[dict[str, Any]] = []

    for name, mutate in CORRUPTIONS:
        bad = deepcopy(base)
        mutate(bad)

        light_detected = False
        strict_detected = False

        try:
            light_world = light_restore(bad)
        except KnowledgeError:
            light_detected = True
            light_world = None

        if light_world is not None:
            try:
                strict_verify(light_world)
            except (KnowledgeError, KeyError, TypeError):
                strict_detected = True

        rows.append(
            {
                "fault": name,
                "light_detected": light_detected,
                "strict_detected": strict_detected,
            }
        )

    return rows


def runtime_independence_probe() -> dict[str, Any]:
    world = build_valid_world(actor_count=2)
    original = KnowledgeWorld._validate_restored_state

    def forbidden(self: KnowledgeWorld) -> None:
        raise AssertionError("strict validator entered normal runtime path")

    KnowledgeWorld._validate_restored_state = forbidden
    try:
        world.fact(
            "runtime_fact",
            subject="npc",
            predicate="state",
            value="ok",
        )
        obs = world.observe(
            "runtime_actor",
            "runtime_fact",
            details={"seen": True},
        )
        rep = world.report("runtime_actor", "runtime_listener", obs)
        view = world.view("runtime_listener", current_only=True)
        snap = world.snapshot()
    finally:
        KnowledgeWorld._validate_restored_state = original

    return {
        "fact_observe_report_view_snapshot_without_strict_validator": (
            rep.startswith("rep_")
            and view.has("seen", True)
            and snap["snapshot_version"] == KnowledgeWorld.SNAPSHOT_VERSION
        )
    }


def _median_ns(samples: list[int]) -> int:
    ordered = sorted(samples)
    return ordered[len(ordered) // 2]


def cost_probe(actor_count: int, repetitions: int = 11) -> dict[str, Any]:
    snapshot = build_valid_world(actor_count=actor_count).snapshot()
    light_samples: list[int] = []
    strict_samples: list[int] = []

    for _ in range(repetitions):
        start = perf_counter_ns()
        world = light_restore(snapshot)
        light_samples.append(perf_counter_ns() - start)

        start = perf_counter_ns()
        strict_verify(world)
        strict_samples.append(perf_counter_ns() - start)

    light = _median_ns(light_samples)
    strict = _median_ns(strict_samples)

    return {
        "actor_count": actor_count,
        "repetitions": repetitions,
        "light_restore_median_ns": light,
        "strict_verify_median_ns": strict,
        "combined_median_ns": light + strict,
        "strict_over_light_ratio": strict / light if light else None,
    }


def build_result() -> dict[str, Any]:
    rows = detection_matrix()
    light_count = sum(row["light_detected"] for row in rows)
    strict_count = sum(row["strict_detected"] for row in rows)

    return {
        "experiment": "ghost_split_cost_validation_v1",
        "rules": [
            "Light restore is intentionally shallow and is not a production recommendation.",
            "Strict validation gets credit only for detecting injected faults after light restore accepted them.",
            "Timing is telemetry, not a pass/fail gate.",
            "Normal runtime independence is tested by making strict validation fatal if entered.",
            "No production change is authorized.",
            "No aggregate product winner is scored.",
        ],
        "runtime_independence": runtime_independence_probe(),
        "detection": {
            "faults": len(rows),
            "rows": rows,
            "light_detected": light_count,
            "strict_detected_after_light_acceptance": strict_count,
        },
        "cost": [
            cost_probe(10),
            cost_probe(100),
            cost_probe(1000),
        ],
        "winner": "NONE",
    }
