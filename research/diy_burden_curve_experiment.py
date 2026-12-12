from __future__ import annotations

import ast
import inspect
import json
from pathlib import Path

from research.diy_burden_curve import STAGES

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research" / "diy_burden_curve.py"

REQUIREMENTS = [
    "actor_local_dictionary",
    "explicit_reports",
    "subset_invention_guard",
    "provenance",
    "idempotent_retry_and_cycle_prevention",
    "whole_record_corrections",
    "downstream_correction_isolation",
    "exact_snapshot_restore",
    "partial_field_corrections",
    "out_of_order_equivalent_corrections",
    "baseline_vs_acquired_namespace",
]

FAILURE_MODES = [
    1,  # invalid observe
    1,  # source ownership
    1,  # invented report
    0,  # provenance is data, not a rejection path by itself
    1,  # cycle
    3,  # unknown/wrong-lineage/already-superseded
    0,  # property of explicit communication
    1,  # unsupported snapshot
    2,  # wrong lineage / invalid field set
    1,  # non-equivalent records
    0,  # namespace separation only
]


def _class_source(cls) -> str:
    return inspect.getsource(cls)


def _cumulative_source(index: int) -> str:
    helper_names = ["CurveError", "_copy", "_subset"]
    module_text = SOURCE.read_text(encoding="utf-8")
    tree = ast.parse(module_text)
    chunks = []
    lines = module_text.splitlines()
    for node in tree.body:
        name = getattr(node, "name", None)
        if name in helper_names:
            chunks.append("\n".join(lines[node.lineno - 1 : node.end_lineno]))
    for cls in STAGES[: index + 1]:
        chunks.append(_class_source(cls))
    return "\n\n".join(chunks)


def _metrics(source: str, cls) -> dict:
    tree = ast.parse(source)
    statements = sum(isinstance(n, ast.stmt) for n in ast.walk(tree))
    decisions = sum(
        isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.comprehension))
        for n in ast.walk(tree)
    )
    branches = sum(isinstance(n, (ast.If, ast.For, ast.While, ast.Try)) for n in ast.walk(tree))
    lines = [
        line
        for line in source.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    public = sorted(
        {
            name
            for base in cls.mro()
            if base is not object
            for name, value in base.__dict__.items()
            if callable(value) and not name.startswith("_")
        }
    )
    return {
        "nonblank_noncomment_lines": len(lines),
        "ast_statements": statements,
        "decision_nodes": decisions,
        "branch_nodes": branches,
        "public_methods": public,
    }


def build_result() -> dict:
    rows = []
    previous = None
    cumulative_failure_modes = 0
    for index, cls in enumerate(STAGES):
        cumulative_failure_modes += FAILURE_MODES[index]
        metrics = _metrics(_cumulative_source(index), cls)
        delta = None
        if previous is not None:
            delta = {
                key: metrics[key] - previous[key]
                for key in (
                    "nonblank_noncomment_lines",
                    "ast_statements",
                    "decision_nodes",
                    "branch_nodes",
                )
            }
        rows.append(
            {
                "stage": index,
                "requirement": REQUIREMENTS[index],
                "class": cls.__name__,
                "metrics": metrics,
                "delta_from_previous": delta,
                "new_failure_modes": FAILURE_MODES[index],
                "cumulative_failure_modes": cumulative_failure_modes,
            }
        )
        previous = metrics

    return {
        "experiment": "diy_burden_curve_v1",
        "rule": "Each stage adds one requirement using cumulative inheritance/refactoring.",
        "winner": "NONE",
        "rows": rows,
    }


def main() -> None:
    print(json.dumps(build_result(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
