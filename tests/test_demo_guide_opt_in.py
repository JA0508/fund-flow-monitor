from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_demo_guide_requires_explicit_opt_in(monkeypatch):
    monkeypatch.setenv("FUND_FLOW_PUBLIC_DEMO", "1")
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=120).run()
    assert not app.exception
    assert not any("截图指南文件" in item.value for item in app.markdown)
    app.checkbox(key="show_demo_guide").check().run()
    assert not app.exception
    assert any("截图指南文件" in item.value for item in app.markdown)
    app.checkbox(key="show_demo_guide").uncheck().run()
    assert not app.exception
    assert not any("截图指南文件" in item.value for item in app.markdown)
