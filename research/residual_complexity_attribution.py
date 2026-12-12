from __future__ import annotations

import ast
import json
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]

CATEGORIES = (
    "input_json_validation",
    "world_truth_registry",
    "observation_ingest",
    "report_provenance_delivery",
    "correction_integrity",
    "view_query_surface",
    "persistence_restore",
    "deterministic_internal_plumbing",
    "module_scaffolding",
)

GHOST_METHOD_CATEGORY = {
    "__init__": "deterministic_internal_plumbing",
    "fact": "world_truth_registry",
    "observe": "observation_ingest",
    "_provenance_actors": "report_provenance_delivery",
    "_find_exact_delivery": "report_provenance_delivery",
    "_actor_supersession_indexes": "correction_integrity",
    "_normalize_field_supersedes": "correction_integrity",
    "_validate_field_supersedes": "correction_integrity",
    "_normalize_supersedes": "correction_integrity",
    "_validate_supersedes": "correction_integrity",
    "_find_equivalent_delivery": "correction_integrity",
    "_redundant_field_correction_target": "correction_integrity",
    "report": "report_provenance_delivery",
    "view": "view_query_surface",
    "snapshot": "persistence_restore",
    "restore": "persistence_restore",
    "truth": "world_truth_registry",
    "_validate_restored_state": "persistence_restore",
    "_require_id": "input_json_validation",
}

FLAT_METHOD_CATEGORY = {
    "__init__": "deterministic_internal_plumbing",
    "_new_id": "deterministic_internal_plumbing",
    "_get": "deterministic_internal_plumbing",
    "_owned": "report_provenance_delivery",
    "_normalize_correction_args": "correction_integrity",
    "_whole_index": "correction_integrity",
    "_validate_equivalent_marker": "correction_integrity",
    "_field_index": "correction_integrity",
    "_validate_correction": "correction_integrity",
    "observe": "observation_ingest",
    "report": "report_provenance_delivery",
    "view": "view_query_surface",
    "snapshot": "persistence_restore",
    "restore": "persistence_restore",
}

TOP_LEVEL_FUNCTION_CATEGORY = {
    "_require_json_value": "input_json_validation",
    "_copy_map": "input_json_validation",
    "_is_subset": "report_provenance_delivery",
    "_copy": "input_json_validation",
    "_subset": "report_provenance_delivery",
}


def _decision_count(nodes: Iterable[ast.AST]) -> int:
    decision_types = (
        ast.If,
        ast.For,
        ast.While,
        ast.Try,
        ast.BoolOp,
        ast.comprehension,
    )
    return sum(isinstance(node, decision_types) for node in nodes)


def _metrics_for_tree(tree: ast.AST) -> dict[str, int]:
    nodes = list(ast.walk(tree))
    return {
        "ast_statements": sum(isinstance(node, ast.stmt) for node in nodes),
        "decision_nodes": _decision_count(nodes),
    }


def _add(bucket: dict[str, dict[str, int]], category: str, metrics: dict[str, int]) -> None:
    if category not in bucket:
        raise ValueError(f"unknown category: {category}")
    for key in ("ast_statements", "decision_nodes"):
        bucket[category][key] += metrics[key]


def _direct_shell_metrics(node: ast.ClassDef) -> dict[str, int]:
    # Count the class statement itself plus direct non-method/class body statements.
    stmt = 1
    decisions = 0
    for child in node.body:
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        child_nodes = list(ast.walk(child))
        stmt += sum(isinstance(n, ast.stmt) for n in child_nodes)
        decisions += _decision_count(child_nodes)
    return {"ast_statements": stmt, "decision_nodes": decisions}


def _new_bucket() -> dict[str, dict[str, int]]:
    return {
        category: {"ast_statements": 0, "decision_nodes": 0}
        for category in CATEGORIES
    }


def _attribute_file(path: Path, *, kind: str) -> dict:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    bucket = _new_bucket()
    symbols: list[dict] = []
    unmapped: list[str] = []

    method_map = GHOST_METHOD_CATEGORY if kind == "ghost" else FLAT_METHOD_CATEGORY

    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            metrics = _metrics_for_tree(node)
            _add(bucket, "module_scaffolding", metrics)
            symbols.append({"symbol": "<import>", "category": "module_scaffolding", **metrics})
            continue

        if isinstance(node, ast.FunctionDef):
            category = TOP_LEVEL_FUNCTION_CATEGORY.get(node.name)
            if category is None:
                unmapped.append(node.name)
                continue
            metrics = _metrics_for_tree(node)
            _add(bucket, category, metrics)
            symbols.append({"symbol": node.name, "category": category, **metrics})
            continue

        if isinstance(node, ast.ClassDef):
            if node.name == "KnowledgeError" or node.name == "DiyCorrectionError":
                category = "input_json_validation"
            elif node.name == "ActorView":
                category = "view_query_surface"
            else:
                category = "module_scaffolding"

            shell = _direct_shell_metrics(node)
            _add(bucket, category, shell)
            symbols.append({"symbol": f"{node.name}<shell>", "category": category, **shell})

            for child in node.body:
                if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue

                if node.name == "ActorView":
                    child_category = "view_query_surface"
                else:
                    child_category = method_map.get(child.name)

                if child_category is None:
                    unmapped.append(f"{node.name}.{child.name}")
                    continue

                metrics = _metrics_for_tree(child)
                _add(bucket, child_category, metrics)
                symbols.append(
                    {
                        "symbol": f"{node.name}.{child.name}",
                        "category": child_category,
                        **metrics,
                    }
                )
            continue

        # Module docstrings, assignments, etc.
        metrics = _metrics_for_tree(node)
        _add(bucket, "module_scaffolding", metrics)
        symbols.append({"symbol": "<module>", "category": "module_scaffolding", **metrics})

    raw = _metrics_for_tree(tree)
    attributed = {
        "ast_statements": sum(v["ast_statements"] for v in bucket.values()),
        "decision_nodes": sum(v["decision_nodes"] for v in bucket.values()),
    }

    return {
        "file": str(path.relative_to(ROOT)),
        "raw": raw,
        "attributed": attributed,
        "categories": bucket,
        "symbols": symbols,
        "unmapped_symbols": sorted(unmapped),
    }


def _assert_exact(result: dict) -> None:
    if result["unmapped_symbols"]:
        raise ValueError(f"unmapped symbols: {result['unmapped_symbols']}")
    if result["raw"] != result["attributed"]:
        raise ValueError(
            f"attribution mismatch raw={result['raw']} attributed={result['attributed']}"
        )


def build_result() -> dict:
    ghost = _attribute_file(ROOT / "ghost_knowledge" / "core.py", kind="ghost")
    flat = _attribute_file(ROOT / "research" / "diy_correction_flattened.py", kind="flat")

    _assert_exact(ghost)
    _assert_exact(flat)

    residual = {}
    for category in CATEGORIES:
        residual[category] = {
            key: ghost["categories"][category][key] - flat["categories"][category][key]
            for key in ("ast_statements", "decision_nodes")
        }

    ghost_total = ghost["raw"]
    flat_total = flat["raw"]

    return {
        "experiment": "ghost_residual_complexity_attribution_v1",
        "rules": [
            "Every AST statement and decision node must be attributed exactly once.",
            "Function-level buckets are structural attribution, not proof of commercial value.",
            "Negative residual values are allowed; they mean the flat candidate uses more structure in that bucket.",
            "No aggregate winner is scored.",
            "No production change is authorized.",
        ],
        "ghost": ghost,
        "flattened_diy": flat,
        "residual_ghost_minus_flat": residual,
        "totals": {
            "ghost": ghost_total,
            "flattened_diy": flat_total,
            "residual": {
                key: ghost_total[key] - flat_total[key]
                for key in ("ast_statements", "decision_nodes")
            },
        },
        "winner": "NONE",
    }


def main() -> None:
    print(json.dumps(build_result(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
