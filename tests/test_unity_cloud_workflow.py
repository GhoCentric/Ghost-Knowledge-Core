from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "unity-package-tests.yml"


def test_unity_cloud_workflow_is_manual_and_package_mode():
    text = WORKFLOW.read_text(encoding="utf-8")

    assert "workflow_dispatch:" in text
    assert "push:" not in text
    assert "pull_request:" not in text
    assert "game-ci/unity-test-runner@v4" in text
    assert "packageMode: true" in text
    assert "unityVersion: 6000.7.0f1" in text
    assert "testMode: editmode" in text


def test_unity_cloud_workflow_uses_secrets_not_literal_credentials():
    text = WORKFLOW.read_text(encoding="utf-8")

    assert "secrets.UNITY_LICENSE" in text
    assert "secrets.UNITY_EMAIL" in text
    assert "secrets.UNITY_PASSWORD" in text
