from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
ROADMAP = ROOT / "docs" / "ROADMAP.md"


def test_readme_puts_live_demo_near_top():
    text = README.read_text(encoding="utf-8")
    lines = text.splitlines()

    assert lines[0] == "# Ghost Knowledge Core"
    top = lines[:14]
    game = "### [GhoCore - Signal Run II (playable game)](https://ghocentric.github.io/Ghost-Knowledge-Core/signal-run/)"
    visualizer = "### [Ghost Knowledge Core - Causal Information Demo (interactive visualizer)](https://ghocentric.github.io/Ghost-Knowledge-Core/)"
    assert top.count("## Live browser demonstrations") == 1
    assert top.count(game) == top.count(visualizer) == 1
    assert top.index("## Live browser demonstrations") < top.index(game) < top.index(visualizer)
    game_description = "\n".join(top[top.index(game)+1:top.index(visualizer)])
    visualizer_description = "\n".join(top[top.index(visualizer)+1:])
    assert "tactical stealth game" in game_description
    assert "conventional knowledge ledger" in game_description
    assert "not a playable stealth game" in visualizer_description
    assert "not a production SDK" in visualizer_description


def test_readme_has_three_point_product_pitch():
    text = README.read_text(encoding="utf-8")

    assert "Stop NPCs from magically knowing everything." in text
    assert "NPCs only know what they actually perceive or are explicitly told." in text
    assert "Keep your existing AI, behavior trees, dialogue, combat, and game logic." in text


def test_roadmap_explicitly_tracks_evaluation_license_and_native_runtime():
    text = ROADMAP.read_text(encoding="utf-8")

    assert "Evaluation-license decision" in text
    assert "Zero-Python native runtime decision" in text
    assert "Native C# parity implementation" in text
    assert "Do not translate Python line-for-line" in text
    assert "Build parity vectors from the Python implementation" in text


def test_native_port_is_after_developer_experience_audit():
    text = ROADMAP.read_text(encoding="utf-8")

    audit = text.index("Developer-experience and competitor audit")
    license_decision = text.index("Evaluation-license decision")
    native_decision = text.index("Zero-Python native runtime decision")
    native_impl = text.index("Native C# parity implementation")

    assert audit < license_decision < native_decision < native_impl
