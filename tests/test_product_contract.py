from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "PRODUCT_CONTRACT.txt"


def _text():
    return CONTRACT.read_text(encoding="utf-8")


def test_product_contract_has_short_core_constitution():
    text = _text()
    assert "CORE_CONSTITUTION_BEGIN" in text
    assert "CORE_CONSTITUTION_END" in text
    assert "Ghost Knowledge Core is deterministic, explicit, inspectable, serializable," in text
    assert "causally explainable, fail-closed, host-controlled, and evidence-gated." in text


def test_constitution_names_non_negotiable_product_boundaries():
    text = _text()
    required = (
        "WORLD_TRUTH_IS_NOT_GLOBAL_ACTOR_KNOWLEDGE=YES",
        "KNOWLEDGE_MOVES_ONLY_BY_EXPLICIT_PERCEPTION_OR_COMMUNICATION=YES",
        "HISTORY_AND_PROVENANCE_MUST_REMAIN_INSPECTABLE=YES",
        "CORRECTIONS_MUST_BE_EXPLICIT=YES",
        "CORRECTIONS_MUST_NOT_TELEPORT_DOWNSTREAM=YES",
        "HOST_GAME_RETAINS_ACTION_AND_BEHAVIOR_AUTHORITY=YES",
        "SNAPSHOT_RESTORE_MUST_PRESERVE_AUTHORITATIVE_STATE=YES",
        "FAIL_CLOSED_ON_INVALID_OR_CORRUPT_STATE=YES",
        "IMPLEMENTATIONS_MUST_PRESERVE_OBSERVABLE_CONTRACT=YES",
        "CORE_SCOPE_MUST_REMAIN_KNOWLEDGE_OWNERSHIP=YES",
        "TRACK_INFORMATION_ONLY_WHEN_OWNERSHIP_TRANSFER_PROVENANCE_OR_ABSENCE_CAN_AFFECT_OBSERVABLE_BEHAVIOR=YES",
    )
    for token in required:
        assert token in text


def test_detailed_contract_sections_still_exist():
    text = _text()
    required = (
        "PROVENANCE_CYCLE_RULES",
        "HARDENING_INVARIANTS",
        "CORRECTION_SUPERSESSION_RULES",
        "PARTIAL_SUPERSESSION_RULES",
        "DOWNSTREAM_CORRECTION_RULES",
        "WORLD_TRUTH_MUST_NOT_AUTOMATICALLY_BECOME_ACTOR_KNOWLEDGE=YES",
        "REPORT_MUST_NOT_CONTAIN_INFORMATION_UNAVAILABLE_TO_SPEAKER=YES",
        "SNAPSHOT_RESTORE_MUST_BE_EXACT=YES",
    )
    for token in required:
        assert token in text


def test_constitution_precedes_detailed_contract():
    text = _text()
    assert text.index("CORE_CONSTITUTION_BEGIN") < text.index("PUBLIC_OPERATIONS=")
    assert text.index("CORE_CONSTITUTION_END") < text.index("PROVENANCE_CYCLE_RULES")
