from pathlib import Path

from streamlit.testing.v1 import AppTest
from unittest.mock import patch


def test_full_brief_requires_explicit_opt_in(monkeypatch):
    from src import insight_brief as observation_brief

    monkeypatch.setenv("FUND_FLOW_PUBLIC_DEMO", "1")
    with patch.object(observation_brief, "build_observation_brief",
                      wraps=observation_brief.build_observation_brief) as builder:
        app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=120).run()
        assert not app.exception
        builder.assert_not_called()
        assert any(item.label == "所选日期短简报" for item in app.expander)
        assert not any(item.key == "brief_template_mode" for item in app.selectbox)
        app.checkbox(key="enable_full_brief").check().run()
        assert not app.exception
        builder.assert_called_once()
        builder.reset_mock()
        app.checkbox(key="enable_full_brief").uncheck().run()
        assert not app.exception
        builder.assert_not_called()
        assert any(item.label == "所选日期短简报" for item in app.expander)
        assert not any(item.key == "brief_template_mode" for item in app.selectbox)


def test_public_demo_rejects_stale_real_source_selection(monkeypatch):
    monkeypatch.setenv("FUND_FLOW_PUBLIC_DEMO", "1")
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=120)
    app.session_state["data_source_mode"] = "真实数据 / 本地缓存"
    app.run()
    assert not app.exception
    assert app.selectbox(key="data_source_mode").options == ["演示样例数据"]
    assert app.session_state["data_source_mode"] == "演示样例数据"


def test_calendar_opens_selected_sample_brief_and_rejects_missing_date(monkeypatch):
    monkeypatch.setenv("FUND_FLOW_PUBLIC_DEMO", "1")
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=120).run()
    assert not app.exception
    assert not any("真实缓存日期" in item.value for item in app.text)
    assert any(item.label == "核心与广度对照" for item in app.expander)
    selected = app.session_state["selected_sample_snapshot_date"]
    app.button(key="open_calendar_brief").click().run()
    assert not app.exception
    assert app.session_state["daily_navigation"] == "我的关注"
    assert app.session_state["selected_sample_snapshot_date"] == selected
    dates = app.selectbox(key="calendar_sample_date").options
    assert selected in dates
    assert "2026-02-01" not in dates
    assert not app.date_input
    app.selectbox(key="calendar_sample_date").select(dates[-1]).run()
    app.button(key="open_calendar_brief").click().run()
    assert not app.exception
    assert app.session_state["selected_sample_snapshot_date"] == dates[-1]
    app.button(key="open_latest_calendar_brief").click().run()
    assert not app.exception
    assert app.session_state["daily_navigation"] == "我的关注"
    assert app.session_state["selected_sample_snapshot_date"] == selected


def test_calendar_no_eligible_dates_has_no_brief_actions(monkeypatch):
    monkeypatch.setenv("FUND_FLOW_PUBLIC_DEMO", "1")
    monkeypatch.setattr("src.calendar_dates.available_calendar_dates", lambda *_: [])
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py", default_timeout=120).run()
    assert not app.exception
    assert not any(button.key in {"open_calendar_brief", "open_latest_calendar_brief"} for button in app.button)
    assert any("不会使用其他来源补齐" in item.value for item in app.info)
    assert any("已排除" in item.value for item in app.warning)
