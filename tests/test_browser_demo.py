from html import unescape
from pathlib import Path
import json
import re
from demo.browser_demo_data import build_browser_demo

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "demo" / "browser" / "index.html"
SCENARIO = ROOT / "demo" / "browser" / "scenario.json"


def _embedded_data():
    text = HTML.read_text(encoding="utf-8")
    match = re.search(r'<script id="scenario-data" type="application/json">(.*?)</script>', text, flags=re.S)
    assert match is not None
    return json.loads(unescape(match.group(1)))


def test_browser_scenario_json_exactly_matches_python_export():
    assert json.loads(SCENARIO.read_text(encoding="utf-8")) == build_browser_demo()


def test_embedded_browser_data_exactly_matches_python_export():
    assert _embedded_data() == build_browser_demo()


def test_browser_demo_has_required_causal_steps():
    events = [step["event"] for step in build_browser_demo()["steps"]]
    assert events == ["world_fact", "observe", "report", "broadcast", "blocked", "observe", "correction", "correction_report", "correction_report", "broadcast"]


def test_browser_demo_final_state_is_asymmetric():
    data = build_browser_demo()
    officer_a = data["final"]["officer_a"]
    officer_b = data["final"]["officer_b"]
    assert any(row.get("vehicle") == "red_sedan" for row in officer_a)
    assert not any("vehicle" in row for row in officer_b)
    assert any(row.get("shirt") == "gray" for row in officer_a)
    assert any(row.get("shirt") == "gray" for row in officer_b)


def test_browser_demo_is_self_contained_no_remote_assets():
    text = HTML.read_text(encoding="utf-8")
    assert "https://" not in text
    assert "http://" not in text
    assert "<link " not in text
    assert "<script src=" not in text
    assert "fetch(" not in text


def test_browser_demo_has_phone_controls():
    text = HTML.read_text(encoding="utf-8")
    assert 'name="viewport"' in text
    assert 'id="prev"' in text
    assert 'id="next"' in text
    assert 'id="auto"' in text
    assert "Auto play" in text


def test_browser_demo_has_explicit_flow_visualization_layer():
    text = HTML.read_text(encoding="utf-8")
    assert 'id="flowLine"' in text
    assert 'id="packet"' in text
    assert 'id="localRing"' in text
    assert 'id="blockedX"' in text
    assert "function renderFlow(step)" in text
    assert "function changedPayload(step)" in text


def test_browser_flow_visuals_distinguish_transfer_local_and_blocked():
    text = HTML.read_text(encoding="utf-8")
    assert "transmitted" in text
    assert "direct/local observation" in text
    assert "blocked transfer" in text
    assert 'step.event==="blocked"' in text
    assert 'step.event==="observe"' in text
    assert 'step.event==="correction"' in text
    assert 'packet.classList.add("show","local")' in text


def test_browser_flow_visuals_do_not_change_embedded_scenario_data():
    assert _embedded_data() == build_browser_demo()


def test_mobile_demo_has_explicit_causal_strip():
    text = HTML.read_text(encoding="utf-8")
    assert 'id="causalStrip"' in text
    assert 'id="causalFrom"' in text
    assert 'id="causalPayload"' in text
    assert 'id="causalTo"' in text
    assert "function renderCausalStrip(step)" in text


def test_mobile_demo_hides_crossing_flow_layer():
    text = HTML.read_text(encoding="utf-8")
    assert ".flow-layer{display:none}" in text
    assert 'id="flowLine"' in text


def test_causal_strip_supports_world_local_transfer_and_blocked_events():
    text = HTML.read_text(encoding="utf-8")
    assert 'step.event==="world_fact"' in text
    assert 'step.event==="blocked"' in text
    assert 'step.event==="observe"' in text
    assert 'step.event==="correction"' in text
    assert 's="✕"' in text


def test_browser_autoplay_uses_timeout_chain_and_restarts_from_end():
    text = HTML.read_text(encoding="utf-8")
    assert "function scheduleAuto()" in text
    assert "setTimeout(" in text
    assert "clearTimeout(timer)" in text
    assert "setInterval(" not in text
    assert "clearInterval(" not in text
    assert "if(index>=DATA.steps.length-1){index=0;render();}" in text


def test_browser_autoplay_button_can_toggle_stop():
    text = HTML.read_text(encoding="utf-8")
    assert 'if(timer!==null){stopAuto();return;}' in text
    assert 'document.getElementById("auto").textContent="Stop"' in text
    assert 'document.getElementById("auto").textContent="Auto play"' in text


def test_browser_demo_has_single_vehicle_what_if_branch():
    text = HTML.read_text(encoding="utf-8")
    assert 'id="whatIf"' in text
    assert 'id="keepLocal"' in text
    assert 'id="reportVehicle"' in text
    assert "Officer A now knows the red sedan" in text
    assert 'branchChoice="local"' in text
    assert 'branchChoice="report"' in text


def test_what_if_branch_does_not_mutate_verified_timeline_data():
    assert _embedded_data() == build_browser_demo()


def test_browser_demo_has_scene_context_and_distinct_world_reference():
    text = HTML.read_text(encoding="utf-8")
    assert 'aria-label="Scene context and world reference"' in text
    assert 'id="worldReference"' in text
    assert "Player / World Reference" in text
    assert "OBJECTIVE SCENE" in text
    assert "A player gets into a fight in the plaza." in text


def test_world_reference_explains_non_omniscience():
    text = HTML.read_text(encoding="utf-8")
    assert "shirt: gray" in text
    assert "direction: west" in text
    assert "vehicle: red sedan" in text
    assert "World truth is not automatically NPC knowledge." in text


def test_scene_context_does_not_change_verified_browser_timeline():
    assert _embedded_data() == build_browser_demo()
