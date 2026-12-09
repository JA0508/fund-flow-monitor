import streamlit as st

from src.market_session_policy import (
    STATE_ELIGIBLE,
    STATE_INELIGIBLE,
    evaluate_market_session_date,
)


_HEADLINES = {
    "today": "今日缓存已保存 · 可用性尚未验证",
    "historical": "今日行情不可用 · 缓存已过期，仅供历史回看",
    "future": "今日行情不可用 · 缓存为未来日期",
    "missing": "今日行情缺失 · 无真实缓存",
}
_COLLECTION_RESULTS = {
    "success": "采集完成，仍需核对缓存",
    "fetch_error": "抓取失败",
    "empty_fetch": "未取得可用数据",
    "contract_error": "数据契约校验失败",
    "write_error": "写入失败",
    "dry_run": "仅试运行，未写入",
    "no_network": "未联网采集",
    "duplicate_skipped": "重复快照未追加",
}


def render_daily_status(view_mode: str, cache: dict, audit: dict) -> None:
    """Display existing cache evidence without upgrading it to readiness."""
    st.subheader("每日数据状态")
    if view_mode in {"SAMPLE", "DEMO"}:
        st.info(f"当前展示 {view_mode}，不代表真实行情。真实缓存与采集记录不在此视图展示。")
        return
    st.warning(_HEADLINES.get(cache.get("staleness_status"), "今日行情可用性未知 · 缓存日期未验证"))
    raw_status = audit.get("latest_run_status")
    audit_status = raw_status if isinstance(raw_status, str) else None
    audit_label = _COLLECTION_RESULTS.get(audit_status, "未知结果")
    if not audit_status:
        audit_label = "采集记录不可验证" if audit.get("log_exists") or raw_status is not None else "无运行记录"
    fields = [
        ("真实缓存日期", cache.get("latest_snapshot_date")),
        ("捕获时间", cache.get("latest_captured_time")),
        ("来源", cache.get("latest_source") or cache.get("latest_provider")),
        ("质量与缺失原因", cache.get("quality_reason")),
        ("最近可读采集结果", audit_label),
        ("采集运行时间", audit.get("latest_run_timestamp")),
    ]
    st.text("\n".join(f"{label}：{value or '未提供'}" for label, value in fields))
    if audit.get("warning_count") or audit.get("malformed_line_count"):
        st.warning("采集日志读取或解析存在异常；可读记录不保证包含最近一次运行，请检查本地采集日志。")
    calendar = evaluate_market_session_date(cache.get("latest_snapshot_date"))
    calendar_label = {
        STATE_ELIGIBLE: "缓存日期符合离线交易日历",
        STATE_INELIGIBLE: "缓存日期不是离线日历中的交易日",
    }.get(calendar["market_session_date_state"], "缓存日期的交易日历未验证")
    st.caption(
        f"{calendar_label}。日历为离线参考，非交易所权威；"
        "今日日期或采集成功均不证明数据完整、来源合格；最近采集记录也不一定对应当前缓存。"
    )
    _render_verification_details(view_mode, cache, audit_status, calendar)


def _render_verification_details(view_mode: str, cache: dict, audit_status: str | None, calendar: dict) -> None:
    start = calendar.get("calendar_coverage_start") or "未声明"
    end = calendar.get("calendar_coverage_end") or "未声明"
    with st.expander("技术校验详情", expanded=False):
        st.text(
            f"当前视图：{view_mode}\n日期状态代码：{cache.get('staleness_status') or 'unknown'}\n"
            f"质量标签：{cache.get('quality_label') or '未提供'}\n"
            f"采集结果代码：{audit_status or '未提供'}"
        )
        st.text(
            f"缓存日期日历校验：{calendar['market_session_date_state']}\n"
            f"日历覆盖范围：{start} 至 {end}\n"
            f"日历来源：{calendar['calendar_source_identity']}\n"
            f"校验原因：{calendar['decision_reason']}"
        )
