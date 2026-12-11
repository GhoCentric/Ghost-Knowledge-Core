import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "integration" / "unity" / "com.ghocentric.ghost-knowledge-core"


def test_unity_package_manifest_is_valid_and_pins_newtonsoft():
    manifest = json.loads((PKG / "package.json").read_text(encoding="utf-8"))
    assert manifest["name"] == "com.ghocentric.ghost-knowledge-core"
    assert manifest["unity"] == "6000.0"
    assert manifest["dependencies"]["com.unity.nuget.newtonsoft-json"] == "3.2.2"


def test_unity_adapter_keeps_transport_separate_from_client():
    client = (PKG / "Runtime" / "GhostKnowledgeClient.cs").read_text(encoding="utf-8")
    transport = (PKG / "Runtime" / "IGhostTransport.cs").read_text(encoding="utf-8")

    assert "IGhostTransport" in client
    assert "HttpGhostTransport" not in client
    assert "Task<JObject> SendAsync" in transport


def test_unity_game_facing_api_matches_verified_bridge_ops():
    client = (PKG / "Runtime" / "GhostKnowledgeClient.cs").read_text(encoding="utf-8")
    ops = set(re.findall(r'\["op"\]\s*=\s*"([^"]+)"', client))

    assert ops == {
        "fact",
        "observe",
        "report_current_fact",
        "records_for_fact",
        "view",
    }


def test_unity_common_flow_does_not_require_record_id_argument():
    client = (PKG / "Runtime" / "GhostKnowledgeClient.cs").read_text(encoding="utf-8")

    start = client.index("ReportCurrentFactAsync")
    end = client.index("RecordsForFactAsync")
    method = client[start:end]

    assert "sourceId" not in method
    assert "source_id" not in method
    assert '"report_current_fact"' in method


def test_unity_sample_is_small_and_uses_fact_level_helper():
    sample = (PKG / "Samples~" / "PlazaWitness" / "PlazaWitnessExample.cs").read_text(
        encoding="utf-8"
    )

    assert "FactAsync" in sample
    assert "ObserveAsync" in sample
    assert "ReportCurrentFactAsync" in sample
    assert "ViewAsync" in sample
    assert "obs_000001" not in sample
    assert len(sample.splitlines()) < 70


def test_unity_editor_test_assembly_exists_and_references_runtime():
    asmdef = json.loads(
        (
            PKG
            / "Tests"
            / "Editor"
            / "GhostKnowledge.Unity.Editor.Tests.asmdef"
        ).read_text(encoding="utf-8")
    )

    assert asmdef["name"] == "GhostKnowledge.Unity.Editor.Tests"
    assert "GhostKnowledge.Unity" in asmdef["references"]
    assert "Unity.Newtonsoft.Json" in asmdef["references"]
    assert asmdef["optionalUnityReferences"] == ["TestAssemblies"]
    assert asmdef["includePlatforms"] == ["Editor"]


def test_unity_contract_tests_cover_all_game_facing_client_methods():
    source = (
        PKG
        / "Tests"
        / "Editor"
        / "GhostKnowledgeClientTests.cs"
    ).read_text(encoding="utf-8")

    for method in (
        "FactAsync",
        "ObserveAsync",
        "ReportCurrentFactAsync",
        "RecordsForFactAsync",
        "ViewAsync",
    ):
        assert method in source

    assert "source_id" in source
    assert "Is.Null" in source
    assert "HttpGhostTransport" in source
