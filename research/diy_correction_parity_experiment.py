from __future__ import annotations

import ast
import json
from pathlib import Path

from ghost_knowledge import KnowledgeError, KnowledgeWorld
from research.diy_correction_parity import DiyCorrectionError, DiyCorrectionWorld

ROOT = Path(__file__).resolve().parents[1]


def _normalized_current(items):
    return [item["details"] for item in items]


def _ghost_case(case: str):
    w = KnowledgeWorld()
    w.fact("f", subject="suspect", predicate="description", value=True)

    if case == "whole":
        old = w.observe("a", "f", details={"shirt": "blue"})
        new = w.observe("a", "f", details={"shirt": "gray"}, supersedes=[old])
        return _normalized_current(w.view("a", current_only=True).items), old != new

    if case == "partial":
        old = w.observe("a", "f", details={"shirt": "blue", "direction": "west"})
        w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        return _normalized_current(w.view("a", current_only=True).items)

    if case == "downstream":
        old = w.observe("a", "f", details={"shirt": "blue", "direction": "west"})
        w.report("a", "b", old)
        w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        return _normalized_current(w.view("b", current_only=True).items)

    if case == "branch":
        old = w.observe("a", "f", details={"shirt": "blue", "direction": "west"})
        b_old = w.report("a", "b", old)
        w.report("a", "c", old)
        new = w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        w.report(
            "a", "b", new,
            supersedes_fields={b_old: ["shirt"]},
        )
        return (
            _normalized_current(w.view("b", current_only=True).items),
            _normalized_current(w.view("c", current_only=True).items),
        )

    if case == "snapshot":
        old = w.observe("a", "f", details={"shirt": "blue", "direction": "west"})
        w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        restored = KnowledgeWorld.restore(w.snapshot())
        return restored.snapshot() == w.snapshot()

    if case == "double_supersede_reject":
        old = w.observe("a", "f", details={"shirt": "blue"})
        w.observe("a", "f", details={"shirt": "gray"}, supersedes=[old])
        try:
            w.observe("a", "f", details={"shirt": "navy"}, supersedes=[old])
        except KnowledgeError:
            return True
        return False

    if case == "partial_duplicate_reject":
        old = w.observe("a", "f", details={"shirt": "blue"})
        w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        try:
            w.observe(
                "a", "f", details={"shirt": "navy"},
                supersedes_fields={old: ["shirt"]},
            )
        except KnowledgeError:
            return True
        return False

    if case == "out_of_order":
        old = w.observe("a", "f", details={"shirt": "blue", "direction": "west"})
        b_old = w.report("a", "b", old)
        a_new = w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        c_new = w.report("a", "c", a_new, details={"shirt": "gray"})
        c_to_b = w.report(
            "c", "b", c_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        late = w.report(
            "a", "b", a_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        history = {i["id"]: i for i in w.view("b", include_status=True).items}
        return (
            _normalized_current(w.view("b", current_only=True).items),
            history[late]["equivalent_to"] == c_to_b,
            history[late]["current"] is False,
        )

    if case == "out_of_order_retry":
        old = w.observe("a", "f", details={"shirt": "blue", "direction": "west"})
        b_old = w.report("a", "b", old)
        a_new = w.observe(
            "a", "f", details={"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        c_new = w.report("a", "c", a_new, details={"shirt": "gray"})
        w.report(
            "c", "b", c_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        first = w.report(
            "a", "b", a_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        second = w.report(
            "a", "b", a_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        return first == second

    raise AssertionError(case)


def _diy_case(case: str):
    w = DiyCorrectionWorld()

    if case == "whole":
        old = w.observe("a", "f", {"shirt": "blue"})
        new = w.observe("a", "f", {"shirt": "gray"}, supersedes=[old])
        return _normalized_current(w.view("a", current_only=True)), old != new

    if case == "partial":
        old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
        w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        return _normalized_current(w.view("a", current_only=True))

    if case == "downstream":
        old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
        w.report("a", "b", old)
        w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        return _normalized_current(w.view("b", current_only=True))

    if case == "branch":
        old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
        b_old = w.report("a", "b", old)
        w.report("a", "c", old)
        new = w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        w.report("a", "b", new, supersedes_fields={b_old: ["shirt"]})
        return (
            _normalized_current(w.view("b", current_only=True)),
            _normalized_current(w.view("c", current_only=True)),
        )

    if case == "snapshot":
        old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
        w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        restored = DiyCorrectionWorld.restore(w.snapshot())
        return restored.snapshot() == w.snapshot()

    if case == "double_supersede_reject":
        old = w.observe("a", "f", {"shirt": "blue"})
        w.observe("a", "f", {"shirt": "gray"}, supersedes=[old])
        try:
            w.observe("a", "f", {"shirt": "navy"}, supersedes=[old])
        except DiyCorrectionError:
            return True
        return False

    if case == "partial_duplicate_reject":
        old = w.observe("a", "f", {"shirt": "blue"})
        w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        try:
            w.observe(
                "a", "f", {"shirt": "navy"},
                supersedes_fields={old: ["shirt"]},
            )
        except DiyCorrectionError:
            return True
        return False

    if case == "out_of_order":
        old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
        b_old = w.report("a", "b", old)
        a_new = w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        c_new = w.report("a", "c", a_new, details={"shirt": "gray"})
        c_to_b = w.report(
            "c", "b", c_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        late = w.report(
            "a", "b", a_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        history = {i["id"]: i for i in w.view("b")}
        return (
            _normalized_current(w.view("b", current_only=True)),
            history[late]["equivalent_to"] == c_to_b,
            history[late]["current"] is False,
        )

    if case == "out_of_order_retry":
        old = w.observe("a", "f", {"shirt": "blue", "direction": "west"})
        b_old = w.report("a", "b", old)
        a_new = w.observe(
            "a", "f", {"shirt": "gray"},
            supersedes_fields={old: ["shirt"]},
        )
        c_new = w.report("a", "c", a_new, details={"shirt": "gray"})
        w.report(
            "c", "b", c_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        first = w.report(
            "a", "b", a_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        second = w.report(
            "a", "b", a_new, details={"shirt": "gray"},
            supersedes_fields={b_old: ["shirt"]},
        )
        return first == second

    raise AssertionError(case)


CASES = [
    "whole",
    "partial",
    "downstream",
    "branch",
    "snapshot",
    "double_supersede_reject",
    "partial_duplicate_reject",
    "out_of_order",
    "out_of_order_retry",
]


def _metrics(path: Path):
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    return {
        "nonblank_noncomment_lines": sum(
            1 for line in source.splitlines()
            if line.strip() and not line.strip().startswith("#")
        ),
        "ast_statements": sum(isinstance(n, ast.stmt) for n in ast.walk(tree)),
        "decision_nodes": sum(
            isinstance(n, (ast.If, ast.For, ast.While, ast.Try, ast.BoolOp, ast.comprehension))
            for n in ast.walk(tree)
        ),
    }


def build_result():
    rows = []
    for case in CASES:
        ghost = _ghost_case(case)
        diy = _diy_case(case)
        rows.append({
            "case": case,
            "parity": ghost == diy,
            "ghost": ghost,
            "diy": diy,
        })
    return {
        "experiment": "diy_correction_parity_v1",
        "winner": "NONE",
        "all_parity": all(row["parity"] for row in rows),
        "rows": rows,
        "diy_metrics": _metrics(ROOT / "research" / "diy_correction_parity.py"),
        "ghost_metrics": _metrics(ROOT / "ghost_knowledge" / "core.py"),
        "interpretation": [
            "This is representative correction-contract parity, not full production equivalence.",
            "DIY parity counts in DIY's favor.",
            "Any mismatch counts against the DIY correction implementation.",
            "No production change is authorized.",
        ],
    }


def main():
    print(json.dumps(build_result(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
