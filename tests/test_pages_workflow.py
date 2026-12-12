from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "pages-demo.yml"


def _text():
    return WF.read_text(encoding="utf-8")


def test_pages_workflow_uses_current_official_actions():
    text = _text()
    assert "actions/checkout@v6" in text
    assert "actions/configure-pages@v5" in text
    assert "actions/upload-pages-artifact@v4" in text
    assert "actions/deploy-pages@v4" in text


def test_pages_workflow_publishes_browser_demo_as_site_root():
    text = _text()
    assert "cp demo/browser/index.html _site/index.html" in text
    assert "path: _site" in text
    assert "pages: write" in text
    assert "id-token: write" in text
    assert "name: github-pages" in text


def test_pages_workflow_separates_build_and_deploy_jobs():
    text = _text()
    assert "  build:" in text
    assert "  deploy:" in text
    assert "needs: build" in text
    assert "name: Build Pages artifact" in text
    assert "name: Deploy Pages artifact" in text


def test_pages_artifact_upload_occurs_before_deploy_job():
    text = _text()
    build_pos = text.index("  build:")
    upload_pos = text.index("actions/upload-pages-artifact@v4")
    deploy_job_pos = text.index("  deploy:")
    deploy_action_pos = text.index("actions/deploy-pages@v4")

    assert build_pos < upload_pos < deploy_job_pos < deploy_action_pos


def test_deploy_job_does_not_checkout_or_rebuild_site():
    text = _text()
    deploy = text.split("  deploy:", 1)[1]

    assert "actions/checkout" not in deploy
    assert "cp demo/browser/index.html" not in deploy
    assert "actions/upload-pages-artifact" not in deploy
    assert "actions/deploy-pages@v4" in deploy
