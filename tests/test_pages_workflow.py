from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / ".github" / "workflows" / "pages-demo.yml"


def test_pages_workflow_uses_current_official_actions():
    text = WF.read_text(encoding="utf-8")
    assert "actions/checkout@v6" in text
    assert "actions/configure-pages@v5" in text
    assert "actions/upload-pages-artifact@v4" in text
    assert "actions/deploy-pages@v4" in text


def test_pages_workflow_publishes_browser_demo_as_site_root():
    text = WF.read_text(encoding="utf-8")
    assert "cp demo/browser/index.html _site/index.html" in text
    assert "path: _site" in text
    assert "pages: write" in text
    assert "id-token: write" in text
    assert "name: github-pages" in text
