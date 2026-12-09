import pytest
from streamlit.testing.v1 import AppTest


@pytest.mark.parametrize("state, headline", [
    ("today", "可用性尚未验证"),
    ("historical", "已过期"),
    ("future", "未来日期"),
    ("missing", "今日行情缺失"),
    ("unknown", "可用性未知"),
])
def test_headlines_do_not_promote_cache_or_collection_success(state, headline):
    app = AppTest.from_string(f'''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {{"staleness_status": {state!r}}}, {{"latest_run_status": "success"}})
''').run()
    assert not app.exception
    assert headline in app.warning[0].value
    assert not app.success


@pytest.mark.parametrize("status, label", [
    ("fetch_error", "抓取失败"),
    ("empty_fetch", "未取得可用数据"),
    ("contract_error", "数据契约校验失败"),
    ("write_error", "写入失败"),
    ("dry_run", "仅试运行，未写入"),
    ("no_network", "未联网采集"),
    ("duplicate_skipped", "重复快照未追加"),
    ("success", "采集完成，仍需核对缓存"),
    ("unexpected", "未知结果"),
])
def test_collection_outcome_is_readable_with_raw_status_in_details(status, label):
    app = AppTest.from_string(f'''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {{}}, {{"latest_run_status": {status!r}, "latest_run_timestamp": "2026-10-22 15:05"}})
''').run()
    assert not app.exception
    primary = app.text[0].value
    assert label in primary
    assert "2026-10-22 15:05" in primary
    assert status not in primary
    assert status in "\n".join(item.value for item in app.expander[0].text)


@pytest.mark.parametrize("status", [[], {"unexpected": "private value"}, 17])
def test_malformed_collector_status_is_unverifiable_not_a_crash(status):
    app = AppTest.from_string(f'''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {{}}, {{"latest_run_status": {status!r}, "log_exists": True}})
''').run()
    assert not app.exception
    assert "采集记录不可验证" in app.text[0].value
    assert "private value" not in "\n".join(item.value for item in app.text)


def test_daily_status_leads_with_conservative_headline_and_discloses_details():
    app = AppTest.from_string('''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {"staleness_status": "historical"}, {})
''').run()
    assert not app.exception
    assert "已过期" in app.warning[0].value
    assert app.expander[0].label == "技术校验详情"
    assert app.expander[0].proto.expanded is False
    assert "日期状态" not in app.text[0].value


def test_daily_entry_exposes_missing_evidence_without_claiming_ready():
    app = AppTest.from_string('''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {"staleness_status": "today", "latest_snapshot_date": "2026-10-22"}, {"latest_run_status": "fetch_error"})
''').run()
    assert not app.exception
    text = "\n".join(item.value for item in app.text)
    assert "2026-10-22" in text
    assert "fetch_error" in text
    assert "未提供" in text
    assert "不证明" in app.caption[0].value


@pytest.mark.parametrize("mode", ["SAMPLE", "DEMO"])
def test_sample_daily_entry_does_not_mix_real_cache_metadata(mode):
    app = AppTest.from_string(f'''
from src.daily_status_ui import render_daily_status
render_daily_status({mode!r}, {{"latest_snapshot_date": "private-date"}}, {{"latest_run_status": "private-run"}})
''').run()
    assert not app.exception
    assert mode in app.info[0].value
    assert "不代表真实行情" in app.info[0].value
    assert not app.text
    assert not app.expander


def test_daily_entry_shows_future_cache_and_capture_source():
    app = AppTest.from_string('''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {"staleness_status": "future", "latest_captured_time": "14:50", "latest_source": "provider", "quality_label": "warning"}, {})
''').run()
    assert not app.exception
    text = "\n".join(item.value for item in app.text)
    assert "未来日期" in app.warning[0].value
    assert "14:50" in text
    assert "provider" in text
    assert "warning" in text
    assert "无运行记录" in text


def test_outside_calendar_coverage_is_visible():
    app = AppTest.from_string('''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {"latest_snapshot_date": "2999-01-01"}, {})
''').run()
    assert not app.exception
    text = "\n".join(item.value for item in app.text)
    assert "market_calendar_unverified" in text
    assert "日历覆盖范围" in text
    assert "outside" in text.lower()
    assert "非交易所权威" in "\n".join(item.value for item in app.caption)
    assert "交易日历未验证" in app.caption[0].value


def test_quality_reason_is_visible_without_raw_collector_error():
    app = AppTest.from_string('''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {"quality_reason": "只有一个时间点，无法判断完整日内变化。"}, {"latest_run_status": "fetch_error", "latest_message": "secret connection details"})
''').run()
    assert not app.exception
    text = "\n".join(item.value for item in app.text)
    assert "只有一个时间点" in app.text[0].value
    assert "secret connection" not in text


def test_broken_audit_is_not_reported_as_no_runs():
    app = AppTest.from_string('''
from src.daily_status_ui import render_daily_status
render_daily_status("CACHE", {}, {"log_exists": True, "warning_count": 1, "warnings": ["private path"]})
''').run()
    assert not app.exception
    text = "\n".join(item.value for item in app.text)
    assert "采集记录不可验证" in text
    assert "无运行记录" not in text
    assert "private path" not in text
