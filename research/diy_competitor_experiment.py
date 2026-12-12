from __future__ import annotations

import ast
import json
from pathlib import Path

from ghost_knowledge import KnowledgeWorld
from research.diy_competitor import DiyKnowledgeStore

ROOT = Path(__file__).resolve().parents[1]

CAPABILITIES = [
    ("actor_local_acquired_knowledge", True, True),
    ("explicit_actor_to_actor_transfer", True, True),
    ("subset_report_guard", True, True),
    ("provenance_chain", True, True),
    ("whole_record_correction", True, True),
    ("downstream_correction_isolation", True, True),
    ("exact_snapshot_restore", True, True),
    ("idempotent_exact_delivery", True, True),
    ("cycle_prevention", True, True),
    ("partial_field_correction", False, True),
    ("out_of_order_equivalent_correction", False, True),
    ("baseline_vs_acquired_namespace", True, False),
]


def _nonblank_code_lines(path: Path) -> int:
    count = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            count += 1
    return count


def _public_methods(cls) -> list[str]:
    return [
        name
        for name, value in cls.__dict__.items()
        if callable(value) and not name.startswith("_")
    ]


def _ast_counts(path: Path) -> dict[str, int]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    statements = sum(isinstance(node, ast.stmt) for node in ast.walk(tree))
    decisions = sum(
        isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp))
        for node in ast.walk(tree)
    )
    return {"ast_statements": statements, "decision_nodes": decisions}


def _shared_scenario() -> dict:
    diy = DiyKnowledgeStore()
    diy.seed_baseline("officer_a", {"role": "police", "knows_dispatch_protocol": True})
    witness = diy.observe(
        "witness_a", "fight_001", {"shirt": "blue", "face_seen": True, "direction": "west"}
    )
    dispatch = diy.report("witness_a", "dispatch", witness)
    officer = diy.report("dispatch", "officer_a", dispatch)
    vehicle = diy.observe("officer_a", "fight_001", {"vehicle": "red_sedan"})
    correction = diy.observe("witness_a", "fight_001", {"shirt": "gray"}, supersedes=witness)
    dispatch_correction = diy.report(
        "witness_a", "dispatch", correction, supersedes=dispatch
    )
    before_broadcast = diy.view("officer_a")
    officer_correction = diy.report(
        "dispatch", "officer_a", dispatch_correction, supersedes=officer
    )
    after_broadcast = diy.view("officer_a")
    restored = DiyKnowledgeStore.restore(diy.snapshot())

    ghost = KnowledgeWorld()
    ghost.fact("fight_001", subject="player", predicate="involved_in", value="fight")
    g_witness = ghost.observe(
        "witness_a",
        "fight_001",
        details={"shirt": "blue", "face_seen": True, "direction": "west"},
    )
    g_dispatch = ghost.report("witness_a", "dispatch", g_witness)
    g_officer = ghost.report("dispatch", "officer_a", g_dispatch)
    ghost.observe("officer_a", "fight_001", details={"vehicle": "red_sedan"})
    g_correction = ghost.observe(
        "witness_a", "fight_001", details={"shirt": "gray"}, supersedes=[g_witness]
    )
    g_dispatch_correction = ghost.report(
        "witness_a", "dispatch", g_correction, supersedes=[g_dispatch]
    )
    ghost_before = ghost.view("officer_a").as_dict()
    ghost.report(
        "dispatch", "officer_a", g_dispatch_correction, supersedes=[g_officer]
    )
    ghost_after = ghost.view("officer_a").as_dict()

    return {
        "diy": {
            "before_broadcast": before_broadcast,
            "after_broadcast": after_broadcast,
            "snapshot_restore_exact": restored.snapshot() == diy.snapshot(),
            "baseline_example": diy.view("officer_a")["baseline"],
            "vehicle_record": vehicle,
            "officer_correction": officer_correction,
        },
        "ghost": {
            "before_broadcast": ghost_before,
            "after_broadcast": ghost_after,
            "baseline_namespace": "NOT_PRESENT_AS_PUBLIC_CORE_OPERATION",
        },
    }


def build_result() -> dict:
    diy_path = ROOT / "research" / "diy_competitor.py"
    ghost_path = ROOT / "ghost_knowledge" / "core.py"
    rows = [
        {"capability": name, "diy": diy, "ghost": ghost}
        for name, diy, ghost in CAPABILITIES
    ]
    return {
        "experiment": "diy_competitor_audit_v1",
        "purpose": "Measure credible DIY developer burden without requiring Ghost to win.",
        "scoring": "NO_AGGREGATE_WINNER; capability/cost telemetry only",
        "code_metrics": {
            "diy": {
                "nonblank_noncomment_lines": _nonblank_code_lines(diy_path),
                **_ast_counts(diy_path),
                "public_methods": _public_methods(DiyKnowledgeStore),
            },
            "ghost": {
                "nonblank_noncomment_lines": _nonblank_code_lines(ghost_path),
                **_ast_counts(ghost_path),
                "public_methods": _public_methods(KnowledgeWorld),
            },
        },
        "capabilities": rows,
        "shared_scenario": _shared_scenario(),
        "interpretation_rules": [
            "DIY advantages count against Ghost.",
            "Ghost-only edge cases do not matter commercially unless developers value them.",
            "Baseline/world-role knowledge is a gap probe, not retroactive Ghost credit.",
            "No production change is authorized by this experiment.",
        ],
    }


def main() -> None:
    print(json.dumps(build_result(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
