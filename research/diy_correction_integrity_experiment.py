from __future__ import annotations

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _metrics(path: Path) -> dict[str, int]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    return {
        "nonblank_noncomment_lines": sum(
            1
            for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ),
        "ast_statements": sum(isinstance(node, ast.stmt) for node in ast.walk(tree)),
        "decision_nodes": sum(
            isinstance(
                node,
                (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.comprehension),
            )
            for node in ast.walk(tree)
        ),
    }


def build_result() -> dict:
    base = _metrics(ROOT / "research" / "diy_correction_parity.py")
    addon = _metrics(ROOT / "research" / "diy_correction_integrity.py")
    ghost = _metrics(ROOT / "ghost_knowledge" / "core.py")

    combined = {
        key: base[key] + addon[key]
        for key in base
    }

    return {
        "experiment": "diy_correction_integrity_candidate_v1",
        "baseline_diy": base,
        "integrity_addon": addon,
        "combined_diy": combined,
        "ghost": ghost,
        "scope": "substantive current-state correction parity; legacy migration and exact compatibility excluded",
        "winner": "NONE",
    }


def main() -> None:
    print(json.dumps(build_result(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
