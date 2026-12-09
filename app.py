from __future__ import annotations

import math
import os
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit_autorefresh import st_autorefresh

from src.chart import build_flow_chart
from src.daily_brief import render_daily_brief
from src.brief_templates import (
    build_brief_compliance_report,
    build_brief_metadata,
    generate_brief_filename,
    get_brief_template_modes,
    is_portfolio_brief_mode,
    render_brief_markdown_with_extra_sections,
    render_brief_markdown_v2,
    validate_brief_markdown_structure,
)
from src.concept_flow import (
    CONCEPT_SECTOR_TYPE,
    get_concept_cache_summary,
    get_concept_latest_snapshot,
    should_refresh_concept_cache,
    summarize_concept_hotspots,
)
from src.config import (
    APP_CN_NAME,
    APP_VERSION,
    DEFAULT_SECTOR_TYPE,
    DEFAULT_TOP_IN,
    DEFAULT_TOP_OUT,
    FETCH_ALLOWED_STATUSES,
    REFRESH_INTERVAL_SECONDS,
    SECTOR_TYPES,
    TIMEZONE,
)
from src.data_source import fetch_sector_flow
from src.fund_profiles import (
    build_fund_summary,
    build_fund_theme_exposure,
    build_holding_related_pool,
    get_funds,
    load_fund_profiles,
    validate_fund_profile,
)
from src.fund_profile_importer import (
    SAMPLE_FUND_PROFILE_CSV,
    build_profile_summary_from_csv,
    build_profile_theme_exposure_table,
    load_fund_profiles_csv,
    merge_profile_exposure_with_theme_radar,
    summarize_profile_observations,
    validate_fund_profiles_csv,
)
from src.intraday_hotspots import (
    build_intraday_hotspot_pool,
    build_intraday_hotspot_summary,
    build_theme_intraday_history,
    calculate_intraday_theme_metrics,
    split_hotspot_sections,
)
from src.insight_brief import (
    build_data_context_summary,
    build_observation_brief,
    render_brief_markdown,
    summarize_holding_pool_for_brief,
    summarize_intraday_for_brief,
    summarize_multi_day_for_brief,
    summarize_taxonomy_coverage_for_brief,
    summarize_theme_radar_for_brief,
    validate_brief_text,
)
from src.history_evidence import (
    build_coverage_matrix,
    build_historical_coverage_summary,
    build_snapshot_manifest,
    classify_historical_evidence_readiness,
    resolve_replay_evidence,
)
from src.local_warehouse import (
    audit_warehouse,
    connect_warehouse,
    get_default_warehouse_path,
    query_available_dates,
    query_warehouse_summary,
    safe_close_connection,
    summarize_warehouse_status,
)
from src.market_time import get_market_status
from src.multi_day_trends import (
    build_daily_theme_snapshots,
    build_multi_day_trend_pool,
    build_multi_day_trend_summary,
    calculate_multi_day_theme_metrics,
    split_multi_day_trend_sections,
)
from src.snapshot_catalog import (
    build_collector_audit_summary,
    build_real_cache_summary,
    build_snapshot_catalog,
    get_latest_snapshot_date,
    get_snapshot_summary,
    infer_view_data_status,
    load_snapshot_by_date,
)
from src.calendar_dates import available_calendar_dates
from src.snapshot_quality import build_snapshot_quality_report
from src.presentation import (
    build_demo_walkthrough_steps,
    build_portfolio_intro_context,
    build_screenshot_checklist,
    get_display_mode_options,
    is_portfolio_mode,
    normalize_display_mode,
    should_show_debug_details,
    sync_brief_theme_from_radar,
)
from src.runtime_profile import (
    build_runtime_profile_notice,
    build_runtime_profile_sidebar_defaults,
    get_runtime_profile,
)
from src.provider_registry import build_provider_registry_summary, get_primary_provider_contract
from src.analytical_eligibility import (
    WORKLOAD_THEME_CONTINUITY,
    build_availability_vs_qualified_readiness,
)
from src.evidence_accumulation import build_evidence_accumulation_report
from src.analytical_robustness import (
    compare_relationship_specifications,
    compare_theme_specifications,
    validate_analytical_robustness_text,
)
from src.sample_data import (
    SAMPLE_DIR,
    build_sample_snapshot_catalog,
    get_latest_sample_date,
    load_sample_snapshot_by_date,
)
from src.storage import append_snapshot, load_latest_ticks, load_today_ticks
from src.theme_concepts import build_theme_concept_summary
from src.theme_coverage import (
    build_overlap_warning_report,
    build_theme_coverage_report,
    build_theme_usage_report,
)
from src.theme_pool import apply_theme_pool_to_ticks, build_theme_snapshot
from src.theme_history import (
    build_theme_history_from_sector_history,
    build_theme_history_matrix,
    build_theme_history_quality_report,
    build_theme_status_timeline,
    get_theme_history_mode_options,
    load_sector_history_from_warehouse,
    normalize_theme_history_mode,
    summarize_theme_history,
    summarize_theme_history_quality,
)
from src.theme_history_brief import (
    build_theme_history_brief_compliance_report,
    build_theme_history_brief_context,
    build_theme_history_brief_points,
    render_theme_history_brief_section,
)
from src.theme_history_viz import (
    build_theme_history_visual_notes,
    build_theme_history_visual_summary,
    get_theme_history_chart_options,
    normalize_theme_history_chart_option,
    prepare_latest_theme_bar_data,
    prepare_status_timeline_compact,
    prepare_theme_history_heatmap_data,
    prepare_theme_history_line_data,
)
from src.watch_snapshot_change import build_watch_snapshot_change
from src.theme_observation_evidence import (
    build_theme_observation_evidence,
    build_theme_research_snapshot,
    get_theme_observation_theme_options,
    render_brief_provenance_section,
    render_theme_extended_evidence_unavailable_section,
    render_theme_research_snapshot_section,
    validate_theme_evidence_text,
)
from src.theme_dynamics import (
    build_theme_dynamics_evidence,
    build_theme_observation_cube,
    render_theme_dynamics_brief_section,
    validate_theme_dynamics_text,
)
from src.theme_regimes import (
    build_theme_regime_evidence,
    render_theme_regime_brief_section,
    validate_theme_regime_text,
)
from src.theme_relationships import (
    build_theme_relationship_evidence,
    build_theme_relationships_from_cube,
    render_theme_relationship_brief_section,
    validate_theme_relationship_text,
)
from src.theme_radar import build_market_temperature, build_theme_radar_snapshot, compare_strict_and_breadth
from src.theme_taxonomy_audit import build_taxonomy_audit_report
from src.theme_taxonomy import (
    audit_theme_name_consistency,
    build_concept_keyword_table,
    build_sector_to_theme_map,
    build_theme_definition_table,
    load_theme_taxonomy,
    validate_theme_taxonomy,
)
from src.transform import normalize_sector_flow
from src.ui_components import (
    inject_global_css,
    render_compact_notice,
    render_divergence_cards,
    render_app_footer,
    render_concept_error_box,
    render_concept_hotspots,
    render_data_trust_panel,
    render_error_box,
    render_brief_download,
    render_brief_overview_cards,
    render_brief_template_meta_cards,
    render_demo_walkthrough_cards,
    render_first_run_guide,
    render_fund_profile_overview,
    render_fund_profile_csv_panel,
    render_fund_summary_cards,
    render_holding_related_table,
    render_header,
    render_historical_evidence_notes,
    render_historical_evidence_summary_cards,
    render_analytical_eligibility_summary_cards,
    render_evidence_accumulation_summary_cards,
    render_hotspot_cards,
    render_intraday_hotspot_overview,
    render_intraday_hotspot_table,
    render_market_temperature_card,
    render_multi_day_trend_cards,
    render_multi_day_trend_overview,
    render_multi_day_trend_table,
    render_rank_tables,
    render_portfolio_intro_card,
    render_public_demo_guide,
    render_screenshot_checklist,
    render_snapshot_catalog_table,
    render_snapshot_quality_cards,
    render_snapshot_quality_notes,
    render_coverage_matrix,
    render_replay_evidence_card,
    render_provider_semantics_panel,
    render_warehouse_date_table,
    render_warehouse_explorer_notes,
    render_warehouse_explorer_summary_cards,
    render_warehouse_explorer_table,
    render_warehouse_notes,
    render_warehouse_status_cards,
    render_csv_warehouse_consistency_cards,
    render_status_bar,
    render_observation_brief_cards,
    render_theme_concept_cards,
    render_theme_coverage_panel,
    render_latest_theme_bar_chart,
    render_status_timeline_compact_table,
    render_theme_history_heatmap,
    render_theme_history_line_chart,
    render_theme_history_matrix,
    render_theme_history_notes,
    render_theme_history_summary_cards,
    render_theme_history_visual_notes,
    render_theme_history_visual_summary_cards,
    render_theme_status_timeline,
    render_theme_taxonomy_panel,
    render_theme_taxonomy_status,
    render_theme_taxonomy_audit_panel,
    render_theme_radar_cards,
    render_theme_observation_contribution_table,
    render_theme_observation_evidence_cards,
    render_theme_observation_threshold_table,
    render_theme_dynamics_evidence_panel,
    render_theme_regime_evidence_panel,
    render_theme_relationship_evidence_panel,
    render_analytical_robustness_panel,
)
from src.utils import get_china_now
from src.watchlist import filter_watchlist_theme_df, get_watchlist_themes, load_watchlist
from src.daily_status_ui import render_daily_status
from src.watchlist_ui import render_personal_watchlist
from src.warehouse_explorer import (
    build_csv_warehouse_consistency_report,
    build_warehouse_explorer_summary,
    get_warehouse_captured_time_overview,
    get_warehouse_available_source_types,
    get_warehouse_date_range,
    get_warehouse_date_overview,
    get_warehouse_sector_sample,
    get_warehouse_source_type_summary,
    load_warehouse_if_exists,
    summarize_csv_warehouse_consistency,
)


st.set_page_config(
    page_title=APP_CN_NAME,
    page_icon=":material/query_stats:",
    layout="wide",
    initial_sidebar_state="auto",
)


def _sync_brief_theme_from_radar() -> None:
    sync_brief_theme_from_radar(st.session_state)


def _mark_brief_theme_user_selected() -> None:
    st.session_state["brief_provenance_theme_user_selected"] = True


def _research_navigation_changed() -> None:
    st.session_state["research_navigation_only"] = True


def _open_calendar_brief(day: str, sample_mode: bool) -> None:
    if sample_mode:
        st.session_state["selected_sample_snapshot_date"] = day
    else:
        st.session_state["snapshot_date_mode"] = "选择历史日期"
        st.session_state["selected_history_snapshot_date"] = day
    st.session_state["daily_navigation"] = "我的关注"
    _research_navigation_changed()


def _prepare_research_navigation() -> bool:
    # Detach conditional widgets from Streamlit's end-of-run widget cleanup.
    for key in (
        "multi_day_evidence_theme", "theme_dynamics_theme", "theme_dynamics_mode_label",
        "relationship_theme_a", "relationship_theme_b", "robustness_kind",
        "theme_history_source_type", "theme_history_mode_label", "theme_history_latest_per_day",
        "theme_history_top_n", "theme_history_chart_option", "theme_history_visual_top_n",
        "theme_history_selected_themes",
    ):
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]
    return bool(st.session_state.pop("research_navigation_only", False))


def _make_demo_data(sector_type: str, now) -> pd.DataFrame:
    names = [
        "电力",
        "PCB",
        "银行",
        "煤炭",
        "证券",
        "有色金属",
        "半导体",
        "机器人",
        "新能源车",
        "AI应用",
        "白酒",
        "医药商业",
        "游戏",
        "光伏设备",
        "军工",
        "算力租赁",
        "房地产",
        "消费电子",
        "低空经济",
        "稀土永磁",
        "CPO",
        "芯片",
        "传媒",
        "钢铁",
        "港口航运",
    ]
    start = (
        pd.Timestamp(now)
        .tz_convert(TIMEZONE)
        .tz_localize(None)
        .normalize()
        + pd.Timedelta(hours=9, minutes=30)
    )
    points = []
    current = pd.Timestamp(now).tz_convert(TIMEZONE).tz_localize(None)
    periods = max(2, min(48, int((current - start).total_seconds() // 300) + 1))
    for step in range(periods):
        captured_at = start + pd.Timedelta(minutes=step * 5)
        for idx, name in enumerate(names):
            direction = 1 if idx < 10 else -1
            amplitude = (idx % 8 + 2) * 1.8
            drift = direction * (step + 1) * (0.32 + idx * 0.015)
            wave = math.sin(step / 2.7 + idx) * amplitude
            billion = drift + wave
            points.append(
                {
                    "trade_date": captured_at.strftime("%Y-%m-%d"),
                    "captured_at": captured_at,
                    "captured_time": captured_at.strftime("%H:%M:%S"),
                    "sector_type": sector_type,
                    "sector_code": f"DEMO{idx:03d}",
                    "sector_name": name,
                    "change_pct": round(math.sin(idx + step / 3) * 2.8, 2),
                    "main_net_inflow_yuan": billion * 100_000_000,
                    "main_net_inflow_billion": billion,
                    "main_net_ratio": round(math.cos(idx / 2 + step / 5) * 6, 2),
                    "super_large_net_inflow_yuan": billion * 60_000_000,
                    "large_net_inflow_yuan": billion * 30_000_000,
                    "medium_net_inflow_yuan": -billion * 15_000_000,
                    "small_net_inflow_yuan": -billion * 10_000_000,
                    "leading_stock": f"示例股{idx + 1}",
                    "source": "DEMO",
                }
            )
    return pd.DataFrame(points)


def _latest_snapshot(ticks_df: pd.DataFrame) -> pd.DataFrame:
    if ticks_df.empty or "captured_at" not in ticks_df.columns:
        return pd.DataFrame()
    df = ticks_df.copy()
    df["captured_at"] = pd.to_datetime(df["captured_at"], errors="coerce")
    if getattr(df["captured_at"].dt, "tz", None) is not None:
        df["captured_at"] = df["captured_at"].dt.tz_convert(TIMEZONE).dt.tz_localize(None)
    df = df.dropna(subset=["captured_at"])
    if df.empty:
        return pd.DataFrame()
    return df[df["captured_at"].eq(df["captured_at"].max())]


def _latest_time(ticks_df: pd.DataFrame, fallback: str) -> str:
    latest = _latest_snapshot(ticks_df)
    if latest.empty:
        return fallback
    value = latest["captured_time"].iloc[0] if "captured_time" in latest.columns else None
    if pd.isna(value) or not value:
        return pd.Timestamp(latest["captured_at"].iloc[0]).strftime("%H:%M:%S")
    return str(value)


def _filter_sector_type(ticks_df: pd.DataFrame, sector_type: str) -> pd.DataFrame:
    if ticks_df.empty or "sector_type" not in ticks_df.columns:
        return ticks_df
    return ticks_df[ticks_df["sector_type"].eq(sector_type)].copy()


def _load_cache_ticks(trade_date: str, sector_type: str) -> pd.DataFrame:
    ticks = _filter_sector_type(load_today_ticks(trade_date), sector_type)
    if ticks.empty:
        ticks = _filter_sector_type(load_latest_ticks(), sector_type)
    return ticks


def _render_requested_eligibility(source_mode, data_dir, readiness, title):
    if not st.button(f"运行 {source_mode} 历史资格分析", key=f"run_eligibility_{source_mode}"):
        st.caption(f"{source_mode} 历史资格分析未运行；历史可读性不代表已通过资格校验。")
        return
    with st.spinner(f"正在分析 {source_mode} 历史证据，耗时取决于历史捕获数量…"):
        try:
            cube = build_theme_observation_cube(source_mode=source_mode, data_dir=data_dir)
            report = build_availability_vs_qualified_readiness(
                readiness, cube, workload=WORKLOAD_THEME_CONTINUITY,
            )
        except Exception as exc:
            st.error(f"{source_mode} 历史资格分析失败（{type(exc).__name__}）；未生成资格结论。")
            return
    render_analytical_eligibility_summary_cards(report, title=title)


def main() -> None:
    inject_global_css()

    project_root = Path(__file__).resolve().parent
    runtime_profile = get_runtime_profile(project_root)
    runtime_sidebar_defaults = build_runtime_profile_sidebar_defaults(runtime_profile)

    now = get_china_now()
    trade_date = now.strftime("%Y-%m-%d")
    market_status = get_market_status(now)
    navigation_only = _prepare_research_navigation()
    can_fetch = market_status in FETCH_ALLOWED_STATUSES
    should_fetch = can_fetch and not navigation_only
    snapshot_catalog_df = build_snapshot_catalog()
    latest_snapshot_date = get_latest_snapshot_date(snapshot_catalog_df)
    sample_catalog_df = build_sample_snapshot_catalog()
    latest_sample_date = get_latest_sample_date(sample_catalog_df)
    real_history_manifest_df = build_snapshot_manifest("data/ticks", source_mode="REAL")
    sample_history_manifest_df = build_snapshot_manifest(SAMPLE_DIR, source_mode="SAMPLE")
    real_history_summary = build_historical_coverage_summary(real_history_manifest_df)
    sample_history_summary = build_historical_coverage_summary(sample_history_manifest_df)
    provider_registry_summary = build_provider_registry_summary(runtime_policy="primary_only")
    primary_provider_contract = get_primary_provider_contract().to_dict()
    real_history_readiness = classify_historical_evidence_readiness(real_history_summary)
    sample_history_readiness = classify_historical_evidence_readiness(sample_history_summary)
    try:
        real_evidence_accumulation = build_evidence_accumulation_report(source_mode="REAL", data_dir="data/ticks")
    except Exception as exc:
        real_evidence_accumulation = {
            "source_mode": "REAL",
            "physical_capture_event_count": 0,
            "qualified_capture_event_count": 0,
            "covered_acquisition_cell_count": 0,
            "missing_acquisition_cell_count": 0,
            "coverage_numerator": 0,
            "coverage_denominator": 0,
            "marginal_contribution_counts": {},
            "warnings": [],
            "errors": [f"REAL evidence accumulation audit unavailable: {exc}"],
            "network_used": False,
        }
    try:
        sample_evidence_accumulation = build_evidence_accumulation_report(source_mode="SAMPLE", data_dir=SAMPLE_DIR)
    except Exception as exc:
        sample_evidence_accumulation = {
            "source_mode": "SAMPLE",
            "physical_capture_event_count": 0,
            "qualified_capture_event_count": 0,
            "covered_acquisition_cell_count": 0,
            "missing_acquisition_cell_count": 0,
            "coverage_numerator": 0,
            "coverage_denominator": 0,
            "marginal_contribution_counts": {},
            "warnings": [],
            "errors": [f"SAMPLE evidence accumulation audit unavailable: {exc}"],
            "network_used": False,
        }
    real_coverage_matrix_df = build_coverage_matrix(real_history_manifest_df)
    sample_coverage_matrix_df = build_coverage_matrix(sample_history_manifest_df)
    snapshot_quality_report = build_snapshot_quality_report()
    warehouse_path = get_default_warehouse_path()
    warehouse_exists = Path(warehouse_path).exists()
    warehouse_summary = {
        "warehouse_path": warehouse_path,
        "snapshot_file_count": 0,
        "snapshot_row_count": 0,
        "local_file_count": 0,
        "sample_file_count": 0,
        "local_row_count": 0,
        "sample_row_count": 0,
        "latest_local_date": None,
        "latest_sample_date": None,
        "captured_time_count": 0,
        "warehouse_label": "warehouse 未创建",
        "warehouse_reason": "尚未创建本地 SQLite warehouse。CSV 路径仍可正常运行，可按命令手动重建查询索引。",
    }
    warehouse_audit = {
        "audit_label": "未审计",
        "warning_count": 0,
        "error_count": 0,
        "warnings": [],
        "errors": [],
        "duplicate_row_count": 0,
        "empty_sector_name_count": 0,
        "invalid_numeric_count": 0,
    }
    warehouse_dates_df = pd.DataFrame()
    if warehouse_exists:
        try:
            warehouse_conn = connect_warehouse(warehouse_path)
            try:
                warehouse_summary = query_warehouse_summary(warehouse_conn)
                warehouse_audit = audit_warehouse(warehouse_conn)
                warehouse_dates_df = query_available_dates(warehouse_conn)
            finally:
                warehouse_conn.close()
        except Exception as exc:
            warehouse_summary["warehouse_label"] = "warehouse 存在问题"
            warehouse_summary["warehouse_reason"] = f"读取本地 SQLite warehouse 失败：{exc}"
            warehouse_audit["audit_label"] = "读取失败"
            warehouse_audit["error_count"] = 1
            warehouse_audit["errors"] = [str(exc)]
    warehouse_status_text = summarize_warehouse_status(warehouse_summary, warehouse_audit)
    warehouse_explorer_conn, warehouse_explorer_status = load_warehouse_if_exists(warehouse_path)
    warehouse_explorer_summary = build_warehouse_explorer_summary(warehouse_explorer_conn)
    warehouse_source_summary_df = pd.DataFrame()
    warehouse_date_overview_df = pd.DataFrame()
    warehouse_captured_time_overview_df = pd.DataFrame()
    csv_warehouse_consistency_report = build_csv_warehouse_consistency_report(warehouse_explorer_conn)
    if warehouse_explorer_conn is not None:
        try:
            warehouse_source_summary_df = get_warehouse_source_type_summary(warehouse_explorer_conn)
            warehouse_date_overview_df = get_warehouse_date_overview(warehouse_explorer_conn)
            warehouse_captured_time_overview_df = get_warehouse_captured_time_overview(warehouse_explorer_conn)
        finally:
            safe_close_connection(warehouse_explorer_conn)
    csv_warehouse_consistency_text = summarize_csv_warehouse_consistency(csv_warehouse_consistency_report)

    with st.sidebar:
        st.header("监测设置")
        if runtime_sidebar_defaults.get("show_runtime_notice"):
            render_compact_notice(
                "Public Demo Runtime",
                build_runtime_profile_notice(runtime_profile),
                tone="warning" if runtime_profile.get("public_demo_enabled") else "info",
            )
        presentation_mode_label = st.selectbox(
            "展示模式",
            get_display_mode_options(),
            index=get_display_mode_options().index(
                runtime_sidebar_defaults.get("presentation_default", "标准模式")
            ),
            key="presentation_mode",
        )
        presentation_mode_label = normalize_display_mode(presentation_mode_label)
        portfolio_mode = is_portfolio_mode(presentation_mode_label)
        show_debug_details = should_show_debug_details(presentation_mode_label)
        st.caption("作品集演示模式会减少调试噪音，但保留 SAMPLE / DEMO / warning 等关键边界提示。")
        st.markdown("### 数据来源")
        public_demo = bool(runtime_profile.get("public_demo_enabled"))
        source_options = ("演示样例数据",) if public_demo else ("真实数据 / 本地缓存", "演示样例数据")
        if public_demo:
            st.session_state["data_source_mode"] = "演示样例数据"
        data_source_mode = st.selectbox(
            "数据来源模式",
            source_options,
            index=0 if public_demo else (1 if runtime_sidebar_defaults.get("data_source_default") == "SAMPLE" else 0),
            key="data_source_mode",
        )
        sample_mode = data_source_mode == "演示样例数据"
        if not sample_mode and snapshot_catalog_df.empty:
            st.warning(
                "当前没有本地真实缓存。公开部署或首次运行时，建议切换到 SAMPLE 演示样例数据体验完整功能。",
                icon=":material/info:",
            )
        st.markdown("### 数据日期 / 历史回放")
        history_mode_requested = False
        if sample_mode:
            st.caption("SAMPLE 只读取仓库内置合成样例数据，不触发 AKShare，也不写入真实 CSV。")
            if sample_catalog_df.empty:
                st.caption("暂无可用演示样例数据，可运行 tools/generate_sample_data.py 生成。")
                selected_snapshot_date = None
            else:
                options = sample_catalog_df["snapshot_date"].astype(str).tolist()
                current_sample_date = st.session_state.get("selected_sample_snapshot_date")
                sample_index = options.index(current_sample_date) if current_sample_date in options else 0
                labels = {
                    row["snapshot_date"]: (
                        f"{row['snapshot_date']} · {int(row['captured_time_count'])} 个时间点 · {row['quality_label']}"
                    )
                    for _, row in sample_catalog_df.iterrows()
                }
                selected_snapshot_date = st.selectbox(
                    "选择样例日期",
                    options,
                    format_func=lambda value: labels.get(value, value),
                    index=sample_index,
                    key="selected_sample_snapshot_date",
                )
        else:
            date_mode = st.selectbox(
                "数据日期",
                ("自动使用最新缓存", "选择历史日期"),
                index=0,
                key="snapshot_date_mode",
            )
            history_mode_requested = date_mode == "选择历史日期"
            selected_snapshot_date = trade_date if can_fetch else (latest_snapshot_date or trade_date)
            if history_mode_requested:
                if snapshot_catalog_df.empty:
                    st.caption("暂无本地 CSV 快照。")
                    selected_snapshot_date = None
                else:
                    options = snapshot_catalog_df["snapshot_date"].astype(str).tolist()
                    current_history_date = st.session_state.get("selected_history_snapshot_date")
                    history_index = options.index(current_history_date) if current_history_date in options else 0
                    labels = {
                        row["snapshot_date"]: (
                            f"{row['snapshot_date']} · {int(row['captured_time_count'])} 个时间点 · {row['quality_label']}"
                        )
                        for _, row in snapshot_catalog_df.iterrows()
                    }
                    selected_snapshot_date = st.selectbox(
                        "选择缓存日期",
                        options,
                        format_func=lambda value: labels.get(value, value),
                        index=history_index,
                        key="selected_history_snapshot_date",
                    )
            elif latest_snapshot_date and not can_fetch:
                st.caption(f"非交易时间自动展示最新缓存：{latest_snapshot_date}")

        advanced_settings = st.expander("高级设置", expanded=False)
        display_mode = advanced_settings.selectbox("数据展示模式", ("基金观察池", "原始板块"), index=0)
        theme_mode_label = None
        theme_mode = "strict_representative"
        if display_mode == "基金观察池":
            theme_mode_label = advanced_settings.selectbox("主题口径", ("严格代表口径", "代表口径", "广度观察"), index=0)
            theme_mode = {
                "严格代表口径": "strict_representative",
                "代表口径": "representative",
                "广度观察": "breadth",
            }[theme_mode_label]
        with advanced_settings:
            multi_day_mode_label = st.selectbox(
                "多日趋势口径",
                ("严格代表口径", "代表口径", "广度观察"),
                index=0,
                key="multi_day_trend_mode_label",
            )
        multi_day_mode = {
            "严格代表口径": "strict_representative",
            "代表口径": "representative",
            "广度观察": "breadth",
        }[multi_day_mode_label]
        sector_options = (DEFAULT_SECTOR_TYPE,) if sample_mode else SECTOR_TYPES
        sector_type = advanced_settings.selectbox("板块类型", sector_options, index=0)
        refresh_interval = advanced_settings.selectbox(
            "刷新间隔",
            (15, 30, 60),
            index=(15, 30, 60).index(REFRESH_INTERVAL_SECONDS),
        )
        top_in = advanced_settings.number_input("净流入 Top N", min_value=1, max_value=30, value=DEFAULT_TOP_IN, step=1)
        top_out = advanced_settings.number_input("净流出 Top N", min_value=1, max_value=40, value=DEFAULT_TOP_OUT, step=1)
        demo_mode = False
        concept_assist_enabled = False
        concept_manual_refresh = False
        if not sample_mode:
            demo_mode = advanced_settings.toggle("启用 DEMO 模式", value=False)
            st.caption("DEMO 仅用于 UI 调试，不代表真实行情。")
            st.markdown("### 概念资金流辅助")
            concept_assist_enabled = st.toggle("启用概念资金流辅助", value=False)
            if concept_assist_enabled:
                concept_manual_refresh = st.button("刷新概念资金流", type="secondary")
                st.caption("概念资金流低频刷新，用于主题热度辅助观察。")

    if not sample_mode and not history_mode_requested:
        st_autorefresh(interval=refresh_interval * 1000, key="fund_flow_refresh")
    error = None
    concept_error = None
    data_status = "CACHE"
    concept_data_status = "CONCEPT_EMPTY"
    concept_status_note = "概念资金流辅助未启用"
    status_note = "暂无可用缓存"
    latest_label = "最新缓存"
    latest_status_time = None
    is_history_replay = bool(
        not demo_mode
        and not sample_mode
        and (
            history_mode_requested
            or (selected_snapshot_date and selected_snapshot_date != trade_date)
        )
    )

    if sample_mode:
        all_ticks_df = load_sample_snapshot_by_date(selected_snapshot_date) if selected_snapshot_date else pd.DataFrame()
        ticks_df = _filter_sector_type(all_ticks_df, sector_type)
        data_status = "SAMPLE" if not all_ticks_df.empty else "EMPTY"
        concept_data_status = "CONCEPT_EMPTY"
        status_note = (
            "SAMPLE 演示样例数据，不代表真实行情。"
            if not all_ticks_df.empty
            else "暂无可用演示样例数据，可运行 tools/generate_sample_data.py 生成。"
        )
        concept_status_note = "SAMPLE 模式下不抓取概念资金流"
        latest_label = "样例时间"
    elif demo_mode:
        ticks_df = _make_demo_data(sector_type, now)
        all_ticks_df = ticks_df.copy()
        data_status = "DEMO"
        concept_data_status = "CONCEPT_EMPTY"
        status_note = "模拟数据，仅用于 UI 调试，不代表真实行情。"
        concept_status_note = "DEMO 模式下不抓取概念资金流"
        latest_label = "模拟时间"
    elif is_history_replay:
        all_ticks_df = load_snapshot_by_date(selected_snapshot_date)
        ticks_df = _filter_sector_type(all_ticks_df, sector_type)
        data_status = "HISTORY" if not all_ticks_df.empty else "EMPTY"
        status_note = (
            "历史回放模式，当前展示本地 CSV 缓存，不代表实时行情。"
            if not all_ticks_df.empty
            else "暂无可用真实缓存，可等待抓取或启用 DEMO 测试 UI。"
        )
        latest_label = "回放时间"
        concept_summary = get_concept_cache_summary(all_ticks_df)
        if concept_summary.get("has_concept_cache"):
            concept_data_status = "CONCEPT_CACHE"
            concept_status_note = "历史回放中的概念缓存"
        else:
            concept_data_status = "CONCEPT_EMPTY"
            concept_status_note = "该日期暂无概念资金流缓存"
    else:
        is_concept_main = sector_type == CONCEPT_SECTOR_TYPE
        all_ticks_df = load_today_ticks(trade_date)
        concept_summary = get_concept_cache_summary(all_ticks_df)
        concept_refresh_due = should_refresh_concept_cache(
            concept_summary.get("latest_concept_captured_at"),
            now,
            max_age_minutes=5,
        )
        last_concept_attempt_at = st.session_state.get("last_concept_attempt_at")
        concept_attempt_due = should_refresh_concept_cache(last_concept_attempt_at, now, max_age_minutes=5)
        concept_should_fetch = (
            (concept_assist_enabled or is_concept_main)
            and should_fetch
            and (
                concept_manual_refresh
                or ((not concept_summary.get("has_concept_cache") or concept_refresh_due) and concept_attempt_due)
            )
        )

        if should_fetch and not is_concept_main:
            try:
                raw = fetch_sector_flow(sector_type=sector_type, indicator="今日")
                snapshot = normalize_sector_flow(raw, sector_type=sector_type, captured_at=now)
                append_snapshot(snapshot)
                data_status = "LIVE"
                status_note = "实时抓取成功"
                latest_label = "最新更新时间"
                latest_status_time = snapshot["captured_time"].iloc[0] if not snapshot.empty else now.strftime("%H:%M:%S")
            except RuntimeError as exc:
                error = str(exc)
                data_status = "CACHE"
                status_note = "本轮抓取失败，当前展示最近缓存"
                latest_label = "最新缓存"
        elif is_concept_main:
            data_status = "CACHE"
            status_note = "概念资金流采用低频策略，当前展示概念缓存"
            latest_label = "最新缓存"
        else:
            data_status = "CACHE"
            status_note = "页签切换只读展示缓存" if navigation_only else "非交易时间，当前展示最近缓存"
            latest_label = "最新缓存"

        if concept_should_fetch:
            st.session_state["last_concept_attempt_at"] = now
            try:
                raw_concept = fetch_sector_flow(sector_type=CONCEPT_SECTOR_TYPE, indicator="今日")
                concept_snapshot = normalize_sector_flow(
                    raw_concept,
                    sector_type=CONCEPT_SECTOR_TYPE,
                    captured_at=now,
                )
                append_snapshot(concept_snapshot)
                concept_data_status = "CONCEPT_LIVE"
                concept_status_note = "概念资金流低频抓取成功"
                if is_concept_main:
                    data_status = "LIVE"
                    status_note = "概念资金流低频抓取成功"
                    latest_label = "最新更新时间"
                    latest_status_time = (
                        concept_snapshot["captured_time"].iloc[0]
                        if not concept_snapshot.empty
                        else now.strftime("%H:%M:%S")
                    )
                all_ticks_df = load_today_ticks(trade_date)
            except RuntimeError as exc:
                concept_error = str(exc)
                concept_data_status = "CONCEPT_ERROR"
                concept_status_note = "概念资金流抓取失败，保留行业主链路"

        concept_summary = get_concept_cache_summary(all_ticks_df)
        if concept_data_status != "CONCEPT_LIVE":
            if concept_data_status == "CONCEPT_ERROR":
                pass
            elif concept_summary.get("has_concept_cache"):
                concept_data_status = "CONCEPT_CACHE"
                concept_status_note = (
                    "概念缓存较旧，可手动刷新。"
                    if should_refresh_concept_cache(concept_summary.get("latest_concept_captured_at"), now, 5)
                    else "当前展示最近概念缓存"
                )
            else:
                concept_data_status = "CONCEPT_EMPTY"
                concept_status_note = (
                    "暂无概念资金流缓存，可点击刷新。"
                    if concept_assist_enabled or is_concept_main
                    else "概念资金流辅助未启用"
                )

        if data_status == "LIVE":
            ticks_df = _filter_sector_type(load_today_ticks(trade_date), sector_type)
        else:
            ticks_df = _load_cache_ticks(trade_date, sector_type)
        if is_concept_main:
            ticks_df = _filter_sector_type(all_ticks_df, CONCEPT_SECTOR_TYPE)

    has_display_cache = (not demo_mode) and (not sample_mode) and (not ticks_df.empty)
    if data_status == "CACHE" and not has_display_cache:
        status_note = "暂无可用缓存"
    active_summary = get_snapshot_summary(all_ticks_df)
    if sample_mode and active_summary["row_count"] == 0:
        data_status = "EMPTY"
        status_note = "暂无可用演示样例数据，可运行 tools/generate_sample_data.py 生成。"
    elif not demo_mode and active_summary["row_count"] == 0:
        data_status = "EMPTY"
        status_note = "暂无可用真实缓存，可等待抓取或启用 DEMO 测试 UI。"
    view_status = infer_view_data_status(
        selected_snapshot_date or "",
        trade_date,
        data_status,
        demo_mode,
        history_mode_requested=history_mode_requested,
        is_sample=sample_mode and active_summary["row_count"] > 0,
    )
    if view_status == "HISTORY":
        data_status = "HISTORY"
        status_note = "历史回放模式，当前展示本地 CSV 缓存，不代表实时行情。"
    elif view_status == "SAMPLE":
        data_status = "SAMPLE"
        status_note = "SAMPLE 演示样例数据，不代表真实行情。"
    elif view_status == "EMPTY":
        data_status = "EMPTY"

    latest_time = _latest_time(ticks_df, now.strftime("%H:%M:%S"))
    if ticks_df.empty and active_summary.get("latest_captured_time"):
        latest_time = str(active_summary["latest_captured_time"])
    if latest_status_time is None:
        latest_status_time = latest_time
    header_date = selected_snapshot_date or trade_date
    if not ticks_df.empty and "trade_date" in ticks_df.columns:
        header_date = str(ticks_df["trade_date"].dropna().iloc[-1])

    active_catalog_df = sample_catalog_df if sample_mode else snapshot_catalog_df
    active_catalog_dir = SAMPLE_DIR if sample_mode else "data/ticks"
    active_source_mode = "SAMPLE" if sample_mode else "REAL"
    active_history_manifest_df = sample_history_manifest_df if sample_mode else real_history_manifest_df
    active_history_summary = sample_history_summary if sample_mode else real_history_summary
    active_history_readiness = sample_history_readiness if sample_mode else real_history_readiness
    active_coverage_matrix_df = sample_coverage_matrix_df if sample_mode else real_coverage_matrix_df
    selected_catalog_row = pd.DataFrame()
    if not active_catalog_df.empty and selected_snapshot_date:
        selected_catalog_row = active_catalog_df[active_catalog_df["snapshot_date"].astype(str).eq(str(selected_snapshot_date))]
    quality_label = selected_catalog_row["quality_label"].iloc[0] if not selected_catalog_row.empty else (
        "DEMO" if demo_mode else ("SAMPLE" if sample_mode and not all_ticks_df.empty else "EMPTY")
    )

    display_ticks_df = ticks_df
    if display_mode == "基金观察池":
        display_ticks_df = apply_theme_pool_to_ticks(ticks_df, theme_mode=theme_mode)
        display_ticks_df = build_theme_radar_snapshot(display_ticks_df)

    fig = build_flow_chart(display_ticks_df, top_in=int(top_in), top_out=int(top_out))
    latest_df = _latest_snapshot(display_ticks_df)
    raw_latest_df = _latest_snapshot(ticks_df)
    concept_cache_summary = get_concept_cache_summary(all_ticks_df)
    concept_latest_df = get_concept_latest_snapshot(all_ticks_df)
    concept_hotspots_df = summarize_concept_hotspots(concept_latest_df, top_n=10)
    radar_theme_df = latest_df
    if display_mode != "基金观察池":
        radar_theme_df = build_theme_snapshot(raw_latest_df, theme_mode="strict_representative")
    watchlist = load_watchlist()
    watchlist = render_personal_watchlist(
        watchlist,
        [item["theme_name"] for item in load_theme_taxonomy().get("themes", []) if item.get("theme_name")],
        project_root / "data/preferences/watchlist.json",
        enabled=os.environ.get("FUND_FLOW_PERSONAL") == "1" and not runtime_profile.get("public_demo_enabled"),
    )
    if watchlist.get("_load_warning"):
        st.warning(watchlist["_load_warning"])
    watchlist_themes = get_watchlist_themes(watchlist)
    concept_summary_df = pd.DataFrame()
    if concept_assist_enabled and not concept_latest_df.empty:
        concept_summary_df = build_theme_concept_summary(concept_latest_df, watchlist_themes)
    radar_theme_df = build_theme_radar_snapshot(
        radar_theme_df,
        concept_summary_df=concept_summary_df if concept_assist_enabled else None,
    )
    strict_theme_df = build_theme_snapshot(raw_latest_df, theme_mode="strict_representative")
    breadth_theme_df = build_theme_snapshot(raw_latest_df, theme_mode="breadth")
    divergence_df = compare_strict_and_breadth(strict_theme_df, breadth_theme_df)
    watchlist_radar_df = filter_watchlist_theme_df(radar_theme_df, watchlist_themes)
    watchlist_divergence_df = filter_watchlist_theme_df(divergence_df, watchlist_themes)
    watchlist_concept_df = filter_watchlist_theme_df(concept_summary_df, watchlist_themes)
    fund_profile = load_fund_profiles()
    fund_profile_warnings = validate_fund_profile(fund_profile)
    fund_exposure_df = build_fund_theme_exposure(get_funds(fund_profile))
    taxonomy = load_theme_taxonomy()
    taxonomy_warnings = validate_theme_taxonomy(taxonomy)
    taxonomy_definition_df = build_theme_definition_table(taxonomy)
    taxonomy_sector_map_df = build_sector_to_theme_map(taxonomy)
    taxonomy_keyword_df = build_concept_keyword_table(taxonomy)
    taxonomy_consistency = audit_theme_name_consistency(
        taxonomy,
        watchlist_themes,
        fund_exposure_df["theme_name"].dropna().astype(str).unique().tolist() if not fund_exposure_df.empty else [],
    )
    coverage_latest_df = _latest_snapshot(_filter_sector_type(all_ticks_df, DEFAULT_SECTOR_TYPE))
    coverage_report = build_theme_coverage_report(coverage_latest_df, taxonomy)
    usage_report_df = build_theme_usage_report(strict_theme_df, taxonomy)
    overlap_warning_df = build_overlap_warning_report(taxonomy)
    taxonomy_audit_report = build_taxonomy_audit_report(
        taxonomy,
        source_mode=active_source_mode,
        data_dir=active_catalog_dir,
    )
    holding_pool_df = build_holding_related_pool(fund_exposure_df, radar_theme_df)
    fund_summary_df = build_fund_summary(holding_pool_df)
    sample_profile_csv_df = load_fund_profiles_csv(SAMPLE_FUND_PROFILE_CSV)
    sample_profile_validation = validate_fund_profiles_csv(sample_profile_csv_df, taxonomy)
    sample_profile_summary_df = build_profile_summary_from_csv(sample_profile_csv_df, sample_profile_validation)
    sample_profile_exposure_df = build_profile_theme_exposure_table(sample_profile_csv_df, taxonomy)
    sample_profile_merged_df = merge_profile_exposure_with_theme_radar(sample_profile_exposure_df, radar_theme_df)
    sample_profile_observation_df = summarize_profile_observations(sample_profile_merged_df)
    intraday_mode = theme_mode if display_mode == "基金观察池" else "breadth"
    intraday_history_df = build_theme_intraday_history(all_ticks_df, mode=intraday_mode)
    intraday_snapshot_count = (
        intraday_history_df["captured_time"].nunique()
        if not intraday_history_df.empty and "captured_time" in intraday_history_df.columns
        else 0
    )
    intraday_metrics_df = calculate_intraday_theme_metrics(intraday_history_df)
    intraday_hotspot_pool_df = build_intraday_hotspot_pool(intraday_metrics_df, top_n=12)
    intraday_sections = split_hotspot_sections(intraday_hotspot_pool_df)
    intraday_summary = build_intraday_hotspot_summary(intraday_hotspot_pool_df)
    available_multi_day_count = (
        int(active_catalog_df[active_catalog_df["is_readable"].fillna(False) & active_catalog_df["industry_rows"].gt(0)]["snapshot_date"].nunique())
        if not active_catalog_df.empty
        else 0
    )
    daily_theme_df = build_daily_theme_snapshots(
        active_catalog_df,
        data_dir=active_catalog_dir,
        mode=multi_day_mode,
        source_mode="SAMPLE" if sample_mode else "REAL",
    )
    multi_day_date_count = (
        int(daily_theme_df["snapshot_date"].nunique())
        if not daily_theme_df.empty and "snapshot_date" in daily_theme_df.columns
        else 0
    )
    multi_day_metrics_df = calculate_multi_day_theme_metrics(daily_theme_df)
    multi_day_trend_pool_df = build_multi_day_trend_pool(multi_day_metrics_df, top_n=12)
    multi_day_sections = split_multi_day_trend_sections(multi_day_trend_pool_df)
    multi_day_summary = build_multi_day_trend_summary(multi_day_trend_pool_df)
    snapshot_count = int(active_summary.get("row_count", 0) or 0)
    captured_time_count = int(active_summary.get("captured_time_count", 0) or 0)
    source_label = "演示样例数据" if sample_mode else "真实数据 / 本地缓存"
    extra_status = None
    if display_mode == "基金观察池":
        extra_status = f"主题口径：{theme_mode_label}"
    theme_note = None
    if display_mode == "基金观察池":
        theme_note = (
            "严格代表口径：只使用主题核心板块的精确匹配，最克制，适合默认观察。"
            if theme_mode == "strict_representative"
            else (
                "代表口径：优先使用核心板块，必要时使用近似板块补充。"
                if theme_mode == "representative"
                else "广度观察：聚合更多相关板块，用于观察主题热度，可能包含上下级重叠，不代表严格净流入。"
            )
        )

    portfolio_intro_context = build_portfolio_intro_context(
        app_version=APP_VERSION,
        view_status=data_status,
        selected_date=selected_snapshot_date or header_date,
        display_mode=presentation_mode_label,
    )

    render_header(header_date, latest_time)
    real_cache_summary = build_real_cache_summary()
    collector_audit_summary = build_collector_audit_summary()
    today_tab, watch_tab, calendar_tab = st.tabs(
        ("今日", "我的关注", "观察日历"),
        on_change=_research_navigation_changed,
        key="daily_navigation",
    )
    with calendar_tab:
        st.caption("SAMPLE 合成样例日期" if sample_mode else "本地真实缓存日期，不代表已验证的源行情日期。")
        calendar_catalog = sample_catalog_df if sample_mode else snapshot_catalog_df
        calendar_dates = available_calendar_dates(calendar_catalog, trade_date)
        st.caption("尚未接入经来源核实的事件清单；此处空白不表示当天没有事件。")
        st.caption("仅列出非未来、可读且包含行业记录和捕获时间的缓存；不代表来源资格或完整性已验证。")
        if len(calendar_dates) < len(calendar_catalog):
            st.warning("已排除未来、无效日期或不可用缓存（空文件、不可读、缺少行业记录或捕获时间）。")
        if calendar_dates:
            calendar_key = "calendar_sample_date" if sample_mode else "calendar_real_date"
            if st.session_state.get(calendar_key) not in calendar_dates:
                st.session_state[calendar_key] = (
                    selected_snapshot_date if selected_snapshot_date in calendar_dates else calendar_dates[0]
                )
            calendar_date = st.selectbox(
                "可用缓存日期", calendar_dates, key=calendar_key,
                on_change=_research_navigation_changed,
            )
            st.button(
                "查看当天关注简报", key="open_calendar_brief",
                on_click=_open_calendar_brief, args=(calendar_date, sample_mode),
            )
        else:
            st.info("当前来源没有可用缓存，不能生成行情简报；不会使用其他来源补齐。")
        if calendar_dates:
            latest_cached_date = calendar_dates[0]
            st.button(
                f"打开最近缓存简报 · {latest_cached_date}",
                key="open_latest_calendar_brief",
                on_click=_open_calendar_brief, args=(latest_cached_date, sample_mode),
                help="只按缓存日期查找，不表示今日行情或来源日期已验证。",
            )
    with today_tab:
        render_daily_status(data_status, real_cache_summary, collector_audit_summary)
        tab_curve = st.expander("查看已保存曲线", expanded=False)
        tab_data = st.expander("数据详情", expanded=False)
    with watch_tab:
        tab_radar = st.container()
        tab_brief = st.expander("完整研究简报（可选）", expanded=False)
        with st.expander("更多研究工具", expanded=False):
            tab_intraday, tab_multi_day, tab_holdings, tab_rank = st.tabs(
                ("日内快照", "历史趋势", "主题暴露示例", "板块排序"),
                on_change=_research_navigation_changed,
                key="research_tab",
            )

    with tab_curve:
        render_status_bar(
            market_status=market_status,
            refresh_interval=refresh_interval,
            data_status=data_status,
            status_note=status_note,
            sector_type=sector_type,
            latest_label=latest_label,
            latest_time=latest_status_time,
            extra_text=extra_status,
            selected_snapshot_date=selected_snapshot_date,
            captured_time_count=captured_time_count,
            quality_label=quality_label,
            data_source_label="SAMPLE synthetic CSV" if sample_mode else None,
        )
        if theme_note:
            st.markdown(
                f"<div class='small-note'>基金观察池会将相近行业/概念归并为基金主题，仅用于辅助观察。{theme_note}</div>",
                unsafe_allow_html=True,
            )
        if captured_time_count < 3 and data_status not in {"EMPTY", "DEMO"}:
            render_compact_notice(
                "快照数量较少",
                "当前时间点数量有限，适合观察已保存状态，曲线仍在形成中。",
                tone="warning",
            )
        if data_status == "HISTORY":
            st.caption("历史回放模式不会触发 AKShare 抓取，也不会写入 CSV。")
        elif data_status == "EMPTY":
            if sample_mode:
                st.caption("暂无可用演示样例数据，可运行 python tools/generate_sample_data.py 生成。")
            else:
                render_first_run_guide("当前没有可用真实缓存或实时抓取暂不可用。")
        elif not can_fetch and not demo_mode and has_display_cache:
            st.caption("非交易时间，展示最近缓存数据。")
        if error and not has_display_cache and not sample_mode:
            render_first_run_guide("本轮真实数据抓取失败，且当前没有可用真实缓存。")
        render_error_box(error, has_cache=has_display_cache)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        st.markdown(
            "<div class='small-note'>主图展示当前净流入 Top 与净流出 Top 的日内时间序列；缓存和模拟状态会在状态条中明确标记。</div>",
            unsafe_allow_html=True,
        )

    with tab_radar:
        st.caption("仅描述已保存的主题状态，不构成投资建议。")
        with st.container():
            evidence_theme_options = get_theme_observation_theme_options(watchlist_radar_df, radar_theme_df)
            if not evidence_theme_options:
                st.markdown(
                    "<div class='rank-panel'><div class='rank-empty'>当前没有可解释的主题观察结果。</div></div>",
                    unsafe_allow_html=True,
                )
            else:
                evidence_theme = st.selectbox(
                    "关注主题",
                    evidence_theme_options,
                    index=0,
                    key="theme_radar_evidence_theme",
                    on_change=_sync_brief_theme_from_radar,
                )
                evidence = build_theme_observation_evidence(
                    raw_latest_df,
                    evidence_theme,
                    theme_mode=theme_mode if display_mode == "基金观察池" else "strict_representative",
                    taxonomy=taxonomy,
                    source_mode=active_source_mode,
                    manifest_df=active_history_manifest_df,
                    as_of_trade_date=selected_snapshot_date or header_date,
                    as_of_captured_time=latest_time,
                )
                research_snapshot = build_theme_research_snapshot(evidence)
                st.metric("当前状态", research_snapshot["observed_state"])
                st.caption(f"{selected_snapshot_date or header_date} · {latest_time or '捕获时间未提供'} · {data_status}")
                st.caption(research_snapshot["source_notice"])
                st.caption("快照覆盖：" + research_snapshot["history_readiness_label"])
                if research_snapshot["limitations"]:
                    st.caption("观察限制：" + "；".join(research_snapshot["limitations"][:3]))
                comparison = build_watch_snapshot_change(
                    ticks_df, evidence_theme, taxonomy=taxonomy,
                    theme_mode=evidence['observation_mode'], source_mode=active_source_mode,
                )
                if comparison['available']:
                    st.caption(
                        f"同日观察：{comparison['previous_time']} {comparison['previous_state']}"
                        f" → {comparison['current_time']} {comparison['current_state']}"
                    )
                    st.caption("仅比较观察状态；累计资金流不作差值。")
                else:
                    st.caption(comparison['reason'])
                daily_brief = render_daily_brief(
                    selected_snapshot_date or header_date, data_status, research_snapshot
                )
                with st.expander("所选日期短简报", expanded=False):
                    st.markdown(daily_brief)
                    render_brief_download(
                        daily_brief,
                        selected_snapshot_date or header_date,
                        validate_brief_text(daily_brief),
                        file_name=f"daily-brief-{selected_snapshot_date or header_date}.md",
                        label="下载短简报",
                    )
                with st.expander("查看成员输入与阈值映射", expanded=False):
                    st.caption(research_snapshot["member_coverage_label"])
                    st.caption(research_snapshot["history_scope_notice"])
                    render_theme_observation_evidence_cards(evidence)
                    render_theme_observation_contribution_table(evidence)
                    st.markdown("<div class='radar-section-title'>状态阈值</div>", unsafe_allow_html=True)
                    render_theme_observation_threshold_table(evidence)

        st.markdown("<div class='radar-section-title'>我的关注状态</div>", unsafe_allow_html=True)
        render_theme_radar_cards(watchlist_radar_df, max_cards=8)
        with st.expander("全市场背景", expanded=False):
            render_market_temperature_card(build_market_temperature(radar_theme_df))
        if concept_assist_enabled:
            st.markdown(
                f"<div class='small-note'>概念状态：{concept_data_status} ｜ {concept_status_note}。概念资金流用于辅助观察，不与行业资金流直接相加。</div>",
                unsafe_allow_html=True,
            )
            if concept_error:
                render_concept_error_box(concept_error, has_cache=concept_cache_summary.get("has_concept_cache", False))
            render_theme_concept_cards(watchlist_concept_df, max_cards=8)
        if not watchlist_divergence_df.empty:
            with st.expander("核心与广度对照", expanded=False):
                render_divergence_cards(watchlist_divergence_df, max_cards=5)
    with tab_intraday:
        st.markdown(
            f"<div class='concept-note'>本页基于所选数据日期 <b>{selected_snapshot_date or '--'}</b> 的本地 CSV 资金流快照，观察主题资金在日内的变化。"
            "结果仅用于解释已发生的资金流状态，不预测未来走势，不构成投资建议。</div>",
            unsafe_allow_html=True,
        )
        if sample_mode:
            render_compact_notice("SAMPLE 样例说明", "当前日内热点来自合成样例快照，用于演示页面能力，不代表真实行情。", tone="warning")
        if intraday_snapshot_count < 2:
            st.markdown(
                "<div class='rank-panel'><div class='rank-empty'>当前快照数量不足，暂无法判断日内变化。请等待更多快照或继续使用实时曲线。</div></div>",
                unsafe_allow_html=True,
            )
        else:
            render_intraday_hotspot_overview(intraday_summary, snapshot_count=intraday_snapshot_count)
            render_hotspot_cards("流入/修复主题", intraday_sections["positive_hotspots"], max_cards=6)
            render_hotspot_cards("日内改善主题", intraday_sections["improving_hotspots"], max_cards=6)
            render_hotspot_cards("承压/走弱主题", intraday_sections["pressure_hotspots"], max_cards=6)
            with st.expander("分化观察主题", expanded=False):
                render_hotspot_cards("分化观察主题", intraday_sections["neutral_hotspots"], max_cards=6)
            render_intraday_hotspot_table(intraday_hotspot_pool_df, max_rows=30)

    if tab_multi_day.open:
        with tab_multi_day:
            st.markdown(
                "<div class='concept-note'>本页基于本地 CSV 快照目录中的多个交易日缓存，观察主题资金在不同日期之间的变化。"
                "结果仅用于解释已保存的历史资金流状态，不预测未来走势，不构成投资建议。"
                f"当前多日趋势口径：<b>{multi_day_mode_label}</b>。"
                f"当前来源：<b>{'演示样例数据目录 sample_data/ticks' if sample_mode else '真实缓存目录 data/ticks'}</b>。</div>",
                unsafe_allow_html=True,
            )
            if multi_day_date_count < 2:
                st.markdown(
                    "<div class='rank-panel'><div class='rank-empty'>当前本地 CSV 日期不足，暂无法判断多日趋势。请等待更多缓存日期或使用历史回放查看单日情况。</div></div>",
                    unsafe_allow_html=True,
                )
            else:
                if multi_day_date_count <= 2:
                    st.markdown(
                        "<div class='concept-note'>当前参与多日趋势的缓存日期较少，结果只适合作为轻量历史观察。</div>",
                        unsafe_allow_html=True,
                    )
                render_multi_day_trend_overview(multi_day_summary, date_count=available_multi_day_count)
                render_multi_day_trend_cards("多日偏强 / 由弱转强主题", multi_day_sections["strength_trends"], max_cards=6)
                render_multi_day_trend_cards("多日改善主题", multi_day_sections["improving_trends"], max_cards=6)
                render_multi_day_trend_cards("多日承压 / 走弱主题", multi_day_sections["pressure_trends"], max_cards=6)
                with st.expander("多日分化主题", expanded=False):
                    render_multi_day_trend_cards("多日分化主题", multi_day_sections["mixed_trends"], max_cards=6)
                render_multi_day_trend_table(multi_day_trend_pool_df, max_rows=30)
                trend_evidence_options = (
                    multi_day_trend_pool_df["theme_name"].dropna().astype(str).tolist()
                    if not multi_day_trend_pool_df.empty and "theme_name" in multi_day_trend_pool_df.columns
                    else []
                )
                if trend_evidence_options:
                    with st.expander("查看多日主题状态证据", expanded=False):
                        trend_evidence_theme = st.selectbox(
                            "选择多日主题证据",
                            list(dict.fromkeys(trend_evidence_options)),
                            index=0,
                            key="multi_day_evidence_theme",
                        )
                        trend_evidence = build_theme_observation_evidence(
                            raw_latest_df,
                            trend_evidence_theme,
                            theme_mode=multi_day_mode,
                            taxonomy=taxonomy,
                            source_mode=active_source_mode,
                            manifest_df=active_history_manifest_df,
                            as_of_trade_date=selected_snapshot_date or header_date,
                            as_of_captured_time=latest_time,
                        )
                        render_theme_observation_evidence_cards(trend_evidence)
                        render_theme_observation_contribution_table(trend_evidence)
                st.markdown("<div class='radar-section-title'>主题动态证据 / Theme Dynamics Evidence</div>", unsafe_allow_html=True)
                dynamics_theme_options = (
                    multi_day_trend_pool_df["theme_name"].dropna().astype(str).tolist()
                    if not multi_day_trend_pool_df.empty and "theme_name" in multi_day_trend_pool_df.columns
                    else radar_theme_df["theme_name"].dropna().astype(str).tolist()
                    if not radar_theme_df.empty and "theme_name" in radar_theme_df.columns
                    else []
                )
                dynamics_theme_options = list(dict.fromkeys(dynamics_theme_options))
                if not dynamics_theme_options:
                    st.markdown(
                        "<div class='rank-panel'><div class='rank-empty'>当前暂无可构建动态证据的主题。</div></div>",
                        unsafe_allow_html=True,
                    )
                else:
                    with st.expander("查看主题动态证据（只读）", expanded=False):
                        d_col1, d_col2 = st.columns(2)
                        with d_col1:
                            dynamics_theme = st.selectbox(
                                "动态证据主题",
                                dynamics_theme_options,
                                index=0,
                                key="theme_dynamics_theme",
                            )
                        with d_col2:
                            dynamics_mode_label = st.selectbox(
                                "动态证据口径",
                                ("严格代表口径", "代表口径", "广度观察"),
                                index=("严格代表口径", "代表口径", "广度观察").index(multi_day_mode_label)
                                if multi_day_mode_label in ("严格代表口径", "代表口径", "广度观察")
                                else 0,
                                key="theme_dynamics_mode_label",
                            )
                        dynamics_mode = {
                            "严格代表口径": "strict_representative",
                            "代表口径": "representative",
                            "广度观察": "breadth",
                        }[dynamics_mode_label]
                        dynamics_cube_df = build_theme_observation_cube(
                            taxonomy=taxonomy,
                            source_mode=active_source_mode,
                            data_dir=active_catalog_dir,
                        )
                        dynamics_evidence = build_theme_dynamics_evidence(
                            dynamics_cube_df,
                            theme_name=dynamics_theme,
                            source_mode=active_source_mode,
                            calculation_mode=dynamics_mode,
                            taxonomy=taxonomy,
                            data_dir=active_catalog_dir,
                        )
                        if active_source_mode == "SAMPLE":
                            render_compact_notice(
                                "SAMPLE 动态证据说明",
                                "当前主题动态证据来自 sample_data/ticks 合成演示数据，不代表真实行情。",
                                tone="warning",
                            )
                        render_theme_dynamics_evidence_panel(dynamics_evidence)
                        st.markdown("<div class='radar-section-title'>结构状态签名 / Structural Regime Evidence</div>", unsafe_allow_html=True)
                        regime_evidence = build_theme_regime_evidence(
                            theme_name=dynamics_theme,
                            source_mode=active_source_mode,
                            calculation_mode=dynamics_mode,
                            taxonomy=taxonomy,
                            data_dir=active_catalog_dir,
                            cube_df=dynamics_cube_df,
                        )
                        if active_source_mode == "SAMPLE":
                            render_compact_notice(
                                "SAMPLE 结构签名说明",
                                "当前结构状态签名来自 sample_data/ticks 合成演示数据，只描述已缓存历史样本，不代表真实行情。",
                                tone="warning",
                            )
                        render_theme_regime_evidence_panel(regime_evidence)
                        st.markdown("<div class='radar-section-title'>主题关系证据 / Cross-Theme Relationship Evidence</div>", unsafe_allow_html=True)
                        if len(dynamics_theme_options) < 2:
                            st.markdown(
                                "<div class='rank-panel'><div class='rank-empty'>当前至少需要两个主题才能构建 cross-theme relationship evidence。</div></div>",
                                unsafe_allow_html=True,
                            )
                        else:
                            r_col1, r_col2 = st.columns(2)
                            with r_col1:
                                relationship_theme_a = st.selectbox(
                                    "Theme A",
                                    dynamics_theme_options,
                                    index=0,
                                    key="relationship_theme_a",
                                )
                            theme_b_options = [item for item in dynamics_theme_options if item != relationship_theme_a]
                            with r_col2:
                                relationship_theme_b = st.selectbox(
                                    "Theme B",
                                    theme_b_options,
                                    index=0,
                                    key="relationship_theme_b",
                                )
                            relationship_bundle = build_theme_relationships_from_cube(
                                dynamics_cube_df,
                                calculation_mode=dynamics_mode,
                                source_mode=active_source_mode,
                                taxonomy=taxonomy,
                            )
                            relationship_evidence = build_theme_relationship_evidence(
                                relationship_bundle.get("pair_observations"),
                                relationship_theme_a,
                                relationship_theme_b,
                                taxonomy=taxonomy,
                            )
                            if active_source_mode == "SAMPLE":
                                render_compact_notice(
                                    "SAMPLE 主题关系证据说明",
                                    "当前 cross-theme relationship evidence 来自 sample_data/ticks 合成演示数据。它只描述 aligned canonical observations，不代表真实行情。",
                                    tone="warning",
                                )
                            render_theme_relationship_evidence_panel(relationship_evidence)
                            topology = relationship_bundle.get("topology_summary")
                            if topology is not None and not topology.empty:
                                with st.expander("Cross-theme topology factual rows", expanded=False):
                                    display_summary = getattr(topology, "attrs", {}).get("display_sufficiency", {})
                                    if display_summary:
                                        st.caption(
                                            "Display sufficiency: "
                                            f"min aligned observations = {display_summary.get('minimum_aligned_observations')}; "
                                            f"min represented trade dates = {display_summary.get('minimum_represented_trade_dates')}; "
                                            f"excluded pair count = {display_summary.get('excluded_pair_count')}."
                                        )
                                    columns = [
                                        "theme_pair",
                                        "aligned_observations",
                                        "represented_trade_dates",
                                        "alignment_gaps",
                                        "taxonomy_jaccard",
                                        "same_sign_count",
                                        "same_sign_observed_share",
                                        "exact_state_agreement_count",
                                        "exact_state_observed_share",
                                        "same_regime_count",
                                        "same_regime_observed_share",
                                        "headline_aligned_regime_different_count",
                                        "display_eligible",
                                        "denominator_context",
                                    ]
                                    st.dataframe(topology[[column for column in columns if column in topology.columns]].head(12), hide_index=True)
                        st.markdown("<div class='radar-section-title'>分析稳健性与证据充分度 / Analytical Robustness Evidence</div>", unsafe_allow_html=True)
                        robustness_options = ("当前主题", "当前主题对") if len(dynamics_theme_options) >= 2 else ("当前主题",)
                        robustness_kind = st.radio(
                            "稳健性审计对象",
                            robustness_options,
                            horizontal=True,
                            key="robustness_kind",
                        )
                        robustness_buckets = (1, 5, 10)
                        if robustness_kind == "当前主题":
                            robustness_theme_result = compare_theme_specifications(
                                dynamics_theme,
                                source_mode=active_source_mode,
                                calculation_mode=dynamics_mode,
                                bucket_minutes=robustness_buckets,
                                taxonomy=taxonomy,
                                data_dir=active_catalog_dir,
                            )
                            if active_source_mode == "SAMPLE":
                                render_compact_notice(
                                    "SAMPLE 稳健性审计说明",
                                    "当前 analytical robustness evidence 来自 sample_data/ticks 合成演示数据，只用于展示规格敏感性和证据充分度流程，不代表真实行情。",
                                    tone="warning",
                                )
                            render_analytical_robustness_panel({"theme_robustness": robustness_theme_result}, analysis_type="theme")
                        elif len(dynamics_theme_options) >= 2:
                            robustness_pair_result = compare_relationship_specifications(
                                relationship_theme_a,
                                relationship_theme_b,
                                source_mode=active_source_mode,
                                calculation_mode=dynamics_mode,
                                bucket_minutes=robustness_buckets,
                                taxonomy=taxonomy,
                                data_dir=active_catalog_dir,
                            )
                            if active_source_mode == "SAMPLE":
                                render_compact_notice(
                                    "SAMPLE 关系稳健性审计说明",
                                    "当前 relationship robustness evidence 来自 sample_data/ticks 合成演示数据；观察区间、分子/分母和日期覆盖只描述合成样本。",
                                    tone="warning",
                                )
                            render_analytical_robustness_panel({"relationship_robustness": robustness_pair_result}, analysis_type="relationship")
            st.markdown("<div class='radar-section-title'>Historical Evidence（只读）</div>", unsafe_allow_html=True)
            render_historical_evidence_notes(
                "该区域只解释 CSV 快照的来源、覆盖日期、captured_time 覆盖、schema fingerprint 和数据契约状态。"
                "它不会访问 AKShare，不会写 CSV，不会写 SQLite，也不做绩效评估或预测。"
            )
            if sample_mode:
                render_compact_notice(
                    "SAMPLE 历史证据说明",
                    "当前历史证据来自 sample_data/ticks 合成演示数据，仅用于展示 lineage / coverage / provenance 流程，不代表真实行情。",
                    tone="warning",
                )
            render_historical_evidence_summary_cards(
                active_history_summary,
                active_history_readiness,
                title="当前数据源历史覆盖证据",
            )
            if selected_snapshot_date:
                replay_evidence = resolve_replay_evidence(
                    selected_snapshot_date,
                    active_history_manifest_df,
                    source_mode="SAMPLE" if sample_mode else "REAL",
                    mode="SAMPLE" if sample_mode else ("HISTORY" if is_history_replay else data_status),
                )
                render_replay_evidence_card(replay_evidence)
            with st.expander("查看 captured_time 覆盖矩阵", expanded=show_debug_details):
                render_coverage_matrix(active_coverage_matrix_df, title="当前数据源 captured_time 覆盖矩阵")
            st.markdown("<div class='radar-section-title'>Warehouse 主题历史观察（只读）</div>", unsafe_allow_html=True)
            st.markdown(
                "<div class='concept-note'>该区域基于本地 SQLite warehouse 中已有的 sector-level 历史索引，"
                "按 theme_taxonomy.json 和现有主题口径聚合为主题级历史观察。CSV 仍是主数据来源，页面不会自动重建 warehouse，也不会写 SQLite 或 CSV。</div>",
                unsafe_allow_html=True,
            )
            theme_history_conn = None
            try:
                theme_history_conn, theme_history_status = load_warehouse_if_exists(warehouse_path)
                if theme_history_conn is None:
                    st.markdown(
                        "<div class='rank-panel'><div class='rank-empty'>当前未创建本地 warehouse。可在本地运行 "
                        "<code>python tools/rebuild_local_warehouse.py --include-sample --clear</code> 后查看主题历史聚合。</div></div>",
                        unsafe_allow_html=True,
                    )
                else:
                    available_sources = get_warehouse_available_source_types(theme_history_conn)
                    source_options = ["ALL"] + [source for source in ("SAMPLE", "LOCAL") if source in available_sources]
                    if len(source_options) == 1:
                        st.markdown(
                            "<div class='rank-panel'><div class='rank-empty'>warehouse 中暂无可查询 source_type。</div></div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        h_col1, h_col2, h_col3, h_col4 = st.columns(4)
                        with h_col1:
                            history_source = st.selectbox(
                                "主题历史 source_type",
                                source_options,
                                index=0,
                                key="theme_history_source_type",
                            )
                        with h_col2:
                            history_mode_label = st.selectbox(
                                "主题历史口径",
                                get_theme_history_mode_options(),
                                index=get_theme_history_mode_options().index("代表口径"),
                                key="theme_history_mode_label",
                            )
                        with h_col3:
                            history_latest_per_day = st.checkbox("每日期最新快照", value=True, key="theme_history_latest_per_day")
                        with h_col4:
                            history_top_n = st.selectbox("主题历史 Top N", [3, 5, 8], index=1, key="theme_history_top_n")
                        date_range = get_warehouse_date_range(
                            theme_history_conn,
                            None if history_source == "ALL" else history_source,
                        )
                        render_theme_history_notes(
                            f"可用日期范围：{date_range.get('min_date') or '--'} 至 {date_range.get('max_date') or '--'}，"
                            f"共 {date_range.get('date_count', 0)} 个日期。当前 source_type：{history_source}。"
                        )
                        sector_history_df = load_sector_history_from_warehouse(
                            theme_history_conn,
                            source_type=None if history_source == "ALL" else history_source,
                            latest_per_day=history_latest_per_day,
                            limit_days=60,
                        )
                        theme_history_df = build_theme_history_from_sector_history(
                            sector_history_df,
                            taxonomy,
                            theme_mode=normalize_theme_history_mode(history_mode_label),
                        )
                        theme_history_summary = summarize_theme_history(theme_history_df, top_n=int(history_top_n))
                        theme_history_quality = build_theme_history_quality_report(sector_history_df, theme_history_df)
                        render_theme_history_summary_cards(theme_history_summary, theme_history_quality)
                        render_theme_history_notes(summarize_theme_history_quality(theme_history_quality))
                        if history_source == "SAMPLE" or (
                            history_source == "ALL" and set(sector_history_df.get("source_type", pd.Series(dtype=str)).dropna().astype(str).str.upper()) == {"SAMPLE"}
                        ):
                            render_compact_notice(
                                "SAMPLE 主题历史说明",
                                "当前主题历史来自 SAMPLE 合成演示数据，仅用于展示主题级历史聚合流程，不代表真实行情。",
                                tone="warning",
                            )
                        matrix_df = build_theme_history_matrix(theme_history_df)
                        timeline_df = build_theme_status_timeline(theme_history_df)
                        st.markdown("<div class='radar-section-title'>主题历史图表</div>", unsafe_allow_html=True)
                        if theme_history_df.empty:
                            st.markdown(
                                "<div class='rank-panel'><div class='rank-empty'>暂无主题历史数据，暂不展示图表。</div></div>",
                                unsafe_allow_html=True,
                            )
                        else:
                            chart_options = get_theme_history_chart_options()
                            default_chart = "主题历史热力矩阵" if portfolio_mode else "主题净流入折线图"
                            chart_col1, chart_col2 = st.columns([1.1, 1.5])
                            with chart_col1:
                                chart_option = st.selectbox(
                                    "主题历史图表类型",
                                    chart_options,
                                    index=chart_options.index(default_chart),
                                    key="theme_history_chart_option",
                                )
                                visual_top_n = st.selectbox(
                                    "图表 Top N",
                                    [3, 5, 8, 10],
                                    index=1,
                                    key="theme_history_visual_top_n",
                                )
                            theme_candidates = (
                                sorted(theme_history_df["theme_name"].dropna().astype(str).unique().tolist())
                                if "theme_name" in theme_history_df.columns
                                else []
                            )
                            with chart_col2:
                                selected_visual_themes = st.multiselect(
                                    "选择主题（可选）",
                                    theme_candidates,
                                    default=[],
                                    help="不选择时按最新日期绝对资金流自动选取 Top N。",
                                    key="theme_history_selected_themes",
                                )
                            normalized_chart_option = normalize_theme_history_chart_option(chart_option)
                            is_sample_only_history = bool(
                                set(sector_history_df.get("source_type", pd.Series(dtype=str)).dropna().astype(str).str.upper()) == {"SAMPLE"}
                            )
                            visual_summary = build_theme_history_visual_summary(theme_history_df, timeline_df, top_n=int(visual_top_n))
                            visual_notes = build_theme_history_visual_notes(
                                source_type=history_source,
                                theme_mode=history_mode_label,
                                latest_per_day=history_latest_per_day,
                                is_sample_only=is_sample_only_history,
                            )
                            render_theme_history_visual_summary_cards(visual_summary)
                            render_theme_history_visual_notes(visual_notes)
                            if is_sample_only_history:
                                render_compact_notice(
                                    "SAMPLE 图表说明",
                                    "当前图表基于 SAMPLE 合成演示数据生成，不代表真实行情。",
                                    tone="warning",
                                )
                            if history_source == "ALL" and len(set(sector_history_df.get("source_type", pd.Series(dtype=str)).dropna().astype(str).str.upper())) > 1:
                                render_compact_notice(
                                    "ALL 来源说明",
                                    "ALL 包含多个 source_type，解释图表时请注意 LOCAL 与 SAMPLE 的数据来源差异。",
                                    tone="info",
                                )
                            if normalized_chart_option == "主题净流入折线图":
                                line_df = prepare_theme_history_line_data(
                                    theme_history_df,
                                    selected_themes=selected_visual_themes,
                                    top_n=int(visual_top_n),
                                )
                                render_theme_history_line_chart(line_df)
                            elif normalized_chart_option == "主题历史热力矩阵":
                                heatmap_df = prepare_theme_history_heatmap_data(theme_history_df, top_n=int(visual_top_n))
                                render_theme_history_heatmap(heatmap_df)
                            elif normalized_chart_option == "最新主题表现柱状图":
                                latest_bar_df = prepare_latest_theme_bar_data(theme_history_df, top_n=int(visual_top_n))
                                render_latest_theme_bar_chart(latest_bar_df)
                            else:
                                timeline_compact_df = prepare_status_timeline_compact(
                                    timeline_df,
                                    selected_themes=selected_visual_themes,
                                    max_rows=80,
                                )
                                with st.expander("查看 compact 主题状态时间线", expanded=show_debug_details):
                                    render_status_timeline_compact_table(timeline_compact_df)
                        with st.expander("查看主题历史矩阵", expanded=show_debug_details):
                            render_theme_history_matrix(matrix_df, "主题历史矩阵")
                        with st.expander("查看主题状态时间线", expanded=show_debug_details):
                            render_theme_status_timeline(timeline_df, "主题状态时间线")
            finally:
                safe_close_connection(theme_history_conn)

    with tab_holdings:
        st.markdown(
            f"<div class='concept-note'>本页基于 <code>config/fund_profiles.json</code> 中的手动主题配置，将关注基金/ETF 映射到所选日期 <b>{selected_snapshot_date or '--'}</b> 的主题资金状态。"
            "它不读取真实账户，也不代表真实基金持仓，不构成投资建议。</div>",
            unsafe_allow_html=True,
        )
        holding_config_source = st.selectbox(
            "配置来源选择",
            ("默认 JSON 配置", "SAMPLE CSV 模板"),
            index=0,
            key="holding_config_source",
        )
        if holding_config_source == "默认 JSON 配置":
            render_fund_profile_overview(fund_profile, fund_profile_warnings, fund_exposure_df)
            render_fund_summary_cards(fund_summary_df, max_cards=8)
            render_holding_related_table(holding_pool_df, max_rows=30)
            with st.expander("查看 SAMPLE CSV 模板校验", expanded=show_debug_details):
                render_fund_profile_csv_panel(
                    SAMPLE_FUND_PROFILE_CSV,
                    sample_profile_validation,
                    sample_profile_summary_df,
                    sample_profile_exposure_df,
                    sample_profile_merged_df,
                    sample_profile_observation_df,
                )
        else:
            st.markdown(
                "<div class='concept-note'>当前展示 SAMPLE CSV 主题暴露模板。该 CSV 不是账户持仓文件，不包含真实金额、份额、成本或收益，"
                "仅用于演示基金/ETF 与主题库的映射流程。</div>",
                unsafe_allow_html=True,
            )
            render_fund_profile_csv_panel(
                SAMPLE_FUND_PROFILE_CSV,
                sample_profile_validation,
                sample_profile_summary_df,
                sample_profile_exposure_df,
                sample_profile_merged_df,
                sample_profile_observation_df,
            )

    with tab_brief:
        enable_full_brief = st.checkbox(
            "生成完整研究简报", value=False, key="enable_full_brief",
            on_change=_research_navigation_changed,
        )
        if enable_full_brief:
            brief_data_context = build_data_context_summary(
                selected_date=selected_snapshot_date or header_date,
                view_status=data_status,
                snapshot_summary=active_summary,
                theme_mode_label=theme_mode_label or "原始板块",
                market_status=market_status,
            )
            brief_radar_summary = summarize_theme_radar_for_brief(radar_theme_df)
            brief_intraday_summary = summarize_intraday_for_brief(intraday_summary, intraday_hotspot_pool_df)
            brief_daily_theme_df = build_daily_theme_snapshots(
                active_catalog_df,
                data_dir=active_catalog_dir,
                mode=multi_day_mode,
                source_mode="SAMPLE" if sample_mode else "REAL",
                as_of_trade_date=selected_snapshot_date or header_date,
            )
            brief_multi_day_pool = build_multi_day_trend_pool(
                calculate_multi_day_theme_metrics(brief_daily_theme_df), top_n=12
            )
            brief_multi_day_summary = summarize_multi_day_for_brief(
                build_multi_day_trend_summary(brief_multi_day_pool), brief_multi_day_pool
            )
            brief_holding_summary = summarize_holding_pool_for_brief(fund_summary_df)
            brief_coverage_summary = summarize_taxonomy_coverage_for_brief(coverage_report, taxonomy_consistency)
            observation_brief = build_observation_brief(
                brief_data_context,
                brief_radar_summary,
                brief_intraday_summary,
                brief_multi_day_summary,
                brief_holding_summary,
                brief_coverage_summary,
            )
            brief_markdown = render_brief_markdown(observation_brief)
            brief_forbidden_hits = validate_brief_text(brief_markdown)
            st.markdown(
                "<div class='concept-note'>本页将当前主题雷达、日内热点、多日趋势、持仓相关池和主题覆盖审计整合为观察简报。"
                "内容仅解释已保存或已展示的资金流状态，不预测未来走势，不构成投资建议。观察简报不触发 AKShare 抓取，也不会写入 CSV。</div>",
                unsafe_allow_html=True,
            )
            brief_template_modes = get_brief_template_modes()
            default_brief_template = "作品集演示简报" if portfolio_mode else "标准简报"
            brief_template_mode = st.selectbox(
                "简报模板选择",
                brief_template_modes,
                index=brief_template_modes.index(default_brief_template),
                key="brief_template_mode",
                help="模板只影响 Markdown 展示结构，不改变主题雷达、日内热点、多日趋势或持仓相关池的计算结果。",
            )
            brief_metadata = build_brief_metadata(
                selected_snapshot_date or header_date,
                data_status,
                theme_mode_label or "原始板块",
                APP_VERSION,
                source_label,
            )
            extra_brief_sections: list[str] = []
            brief_theme_options = get_theme_observation_theme_options(watchlist_radar_df, radar_theme_df)
            radar_selected_theme = st.session_state.get("theme_radar_evidence_theme")
            brief_theme_index = (
                brief_theme_options.index(radar_selected_theme)
                if radar_selected_theme in brief_theme_options
                else 0
            )
            if "brief_provenance_theme" in st.session_state:
                brief_theme_index = None
            brief_provenance_theme = (
                st.selectbox(
                    "选择简报主题证据",
                    brief_theme_options,
                    index=brief_theme_index,
                    key="brief_provenance_theme",
                    on_change=_mark_brief_theme_user_selected,
                    help="首次打开时默认沿用主题雷达当前选择；该选择只决定简报中展示哪一个主题的观察证据，不改变主题雷达或其他计算。",
                )
                if brief_theme_options
                else None
            )
            with st.expander("可选：本地 Warehouse 历史摘要", expanded=False):
                include_theme_history_brief = st.checkbox(
                    "在简报中附加主题历史摘要",
                    value=False,
                    key="brief_include_theme_history",
                    help="只读读取本地 warehouse 中已有主题历史；不会自动重建 warehouse，也不会写 SQLite 或 CSV。",
                )
                st.caption("未勾选时，简报仍会保留当前主题观察、来源口径和可用的扩展证据。")
            include_extended_brief = st.checkbox(
                "附加扩展证据（动态、结构、关系与稳健性，耗时较长）",
                value=False,
                key="brief_include_extended_evidence",
            )
            if brief_provenance_theme:
                brief_provenance_evidence = build_theme_observation_evidence(
                    raw_latest_df,
                    brief_provenance_theme,
                    theme_mode=theme_mode if display_mode == "基金观察池" else "strict_representative",
                    taxonomy=taxonomy,
                    source_mode=active_source_mode,
                    manifest_df=active_history_manifest_df,
                    as_of_trade_date=selected_snapshot_date or header_date,
                    as_of_captured_time=latest_time,
                )
                brief_research_snapshot_section = render_theme_research_snapshot_section(brief_provenance_evidence)
                if not validate_theme_evidence_text(brief_research_snapshot_section):
                    extra_brief_sections.append(brief_research_snapshot_section)
                brief_provenance_section = render_brief_provenance_section(brief_provenance_evidence)
                if not validate_theme_evidence_text(brief_provenance_section):
                    extra_brief_sections.append(brief_provenance_section)
                if include_extended_brief:
                    try:
                        brief_dynamics_cube = build_theme_observation_cube(
                            taxonomy=taxonomy,
                            source_mode=active_source_mode,
                            data_dir=active_catalog_dir,
                            as_of_trade_date=selected_snapshot_date or header_date,
                        )
                        brief_dynamics_evidence = build_theme_dynamics_evidence(
                            brief_dynamics_cube,
                            theme_name=brief_provenance_theme,
                            source_mode=active_source_mode,
                            calculation_mode=theme_mode if display_mode == "基金观察池" else "strict_representative",
                            taxonomy=taxonomy,
                            data_dir=active_catalog_dir,
                        )
                        brief_dynamics_section = render_theme_dynamics_brief_section(brief_dynamics_evidence)
                        if not validate_theme_dynamics_text(brief_dynamics_section):
                            extra_brief_sections.append(brief_dynamics_section)
                        brief_regime_evidence = build_theme_regime_evidence(
                            theme_name=brief_provenance_theme,
                            source_mode=active_source_mode,
                            calculation_mode=theme_mode if display_mode == "基金观察池" else "strict_representative",
                            taxonomy=taxonomy,
                            data_dir=active_catalog_dir,
                            cube_df=brief_dynamics_cube,
                        )
                        brief_regime_section = render_theme_regime_brief_section(brief_regime_evidence)
                        if not validate_theme_regime_text(brief_regime_section):
                            extra_brief_sections.append(brief_regime_section)
                        relationship_theme_candidates = (
                            radar_theme_df["theme_name"].dropna().astype(str).tolist()
                            if not radar_theme_df.empty and "theme_name" in radar_theme_df.columns
                            else []
                        )
                        relationship_theme_candidates = [item for item in dict.fromkeys(relationship_theme_candidates) if item != brief_provenance_theme]
                        if relationship_theme_candidates:
                            brief_relationship_bundle = build_theme_relationships_from_cube(
                                brief_dynamics_cube,
                                calculation_mode=theme_mode if display_mode == "基金观察池" else "strict_representative",
                                source_mode=active_source_mode,
                                taxonomy=taxonomy,
                            )
                            brief_relationship_evidence = build_theme_relationship_evidence(
                                brief_relationship_bundle.get("pair_observations"),
                                brief_provenance_theme,
                                relationship_theme_candidates[0],
                                taxonomy=taxonomy,
                            )
                            brief_relationship_section = render_theme_relationship_brief_section(brief_relationship_evidence)
                            if not validate_theme_relationship_text(brief_relationship_section):
                                extra_brief_sections.append(brief_relationship_section)
                            brief_relationship_robustness = compare_relationship_specifications(
                                brief_provenance_theme,
                                relationship_theme_candidates[0],
                                source_mode=active_source_mode,
                                calculation_mode=theme_mode if display_mode == "基金观察池" else "strict_representative",
                                bucket_minutes=(1, 5, 10),
                                taxonomy=taxonomy,
                                data_dir=active_catalog_dir,
                                as_of_trade_date=selected_snapshot_date or header_date,
                            )
                            same_sign_range = brief_relationship_robustness.get("same_sign_observed_share_range", {})
                            aligned_range = brief_relationship_robustness.get("aligned_observation_count_range", {})
                            date_range = brief_relationship_robustness.get("represented_trade_date_count_range", {})
                            robustness_section = "\n".join(
                                [
                                    "## 分析规格与证据充分度说明",
                                    "",
                                    f"- 主题对：`{brief_relationship_robustness.get('theme_pair')}`；source_mode：`{active_source_mode}`。",
                                    "- 规格范围：预声明 1/5/10 分钟 captured-time bucket，默认物化策略保持 `latest_valid_snapshot_in_bucket`。",
                                    f"- aligned observations 区间：{aligned_range.get('min')}–{aligned_range.get('max')}；represented trade dates 区间：{date_range.get('min')}–{date_range.get('max')}。",
                                    f"- same-sign observed share 区间：{same_sign_range.get('min')}–{same_sign_range.get('max')}；该区间只描述已评估规格下的历史观察差异。",
                                    "- 以上不构成置信分数，不是显著性检验，也不预测未来走势。",
                                ]
                            )
                            if active_source_mode == "SAMPLE":
                                robustness_section += "\n- SAMPLE 说明：该稳健性说明基于合成演示数据，不代表真实行情。"
                            if not validate_analytical_robustness_text(robustness_section):
                                extra_brief_sections.append(robustness_section)
                    except Exception:
                        extended_evidence_notice = render_theme_extended_evidence_unavailable_section(brief_provenance_theme)
                        if not validate_theme_evidence_text(extended_evidence_notice):
                            extra_brief_sections.append(extended_evidence_notice)
                        render_compact_notice(
                            "部分扩展主题证据暂不可用",
                            "基础主题观察和数据来源口径仍可生成；本次简报会明确记录缺失的动态、结构或关系证据。",
                            tone="warning",
                        )
                else:
                    extra_brief_sections.append("## 扩展证据未运行\n\n本次未运行动态、结构、关系及稳健性分析；不代表这些证据已通过校验。基础主题观察和来源口径保留。")
                    st.caption("扩展证据未运行；本次简报保留基础主题观察与来源口径。")
            theme_history_brief_section = ""
            theme_history_brief_compliance = {
                "forbidden_hits": [],
                "compliance_label": "未启用",
                "compliance_reason": "未启用 Warehouse 主题历史摘要。",
            }
            theme_history_brief_context = {}
            if include_theme_history_brief:
                brief_history_conn = None
                try:
                    brief_history_conn, brief_history_status = load_warehouse_if_exists(warehouse_path)
                    if brief_history_conn is None:
                        render_compact_notice(
                            "主题历史摘要暂不可用",
                            "当前未创建本地 warehouse，观察简报仍可正常生成。可运行 python tools/rebuild_local_warehouse.py --include-sample --clear 后加入主题历史摘要。",
                            tone="info",
                        )
                        theme_history_brief_context = build_theme_history_brief_context(
                            None,
                            source_type="SAMPLE" if data_status == "SAMPLE" else "LOCAL",
                            theme_mode="代表口径",
                        )
                    else:
                        brief_history_source = "SAMPLE" if data_status == "SAMPLE" else "LOCAL"
                        brief_history_mode = normalize_theme_history_mode("代表口径")
                        brief_sector_history = load_sector_history_from_warehouse(
                            brief_history_conn,
                            source_type=brief_history_source,
                            end_date=selected_snapshot_date or header_date,
                            latest_per_day=True,
                        )
                        brief_theme_history = build_theme_history_from_sector_history(
                            brief_sector_history,
                            taxonomy,
                            theme_mode=brief_history_mode,
                        )
                        brief_history_summary = summarize_theme_history(brief_theme_history, top_n=5)
                        brief_history_quality = build_theme_history_quality_report(brief_sector_history, brief_theme_history)
                        brief_history_visual = build_theme_history_visual_summary(brief_theme_history, top_n=5)
                        theme_history_brief_context = build_theme_history_brief_context(
                            brief_history_summary,
                            brief_history_quality,
                            brief_history_visual,
                            source_type=brief_history_source,
                            theme_mode=brief_history_mode,
                            latest_per_day=True,
                        )
                        theme_history_brief_section = render_theme_history_brief_section(theme_history_brief_context)
                        theme_history_brief_compliance = build_theme_history_brief_compliance_report(theme_history_brief_section)
                        extra_brief_sections.append(theme_history_brief_section)
                except Exception as exc:
                    render_compact_notice("主题历史摘要读取失败", f"读取 warehouse 主题历史摘要失败：{exc}", tone="warning")
                    theme_history_brief_context = build_theme_history_brief_context(None, source_type="ALL", theme_mode="代表口径")
                finally:
                    safe_close_connection(brief_history_conn)

            brief_markdown_v2 = render_brief_markdown_with_extra_sections(
                observation_brief,
                template_mode=brief_template_mode,
                metadata=brief_metadata,
                extra_sections=extra_brief_sections,
            )
            brief_compliance = build_brief_compliance_report(brief_markdown_v2)
            brief_structure = validate_brief_markdown_structure(brief_markdown_v2)
            brief_v2_forbidden_hits = list(brief_compliance.get("forbidden_hits", [])) + list(
                theme_history_brief_compliance.get("forbidden_hits", [])
            )
            brief_file_name = generate_brief_filename(selected_snapshot_date or header_date, brief_template_mode)
            if data_status == "EMPTY":
                render_first_run_guide("当前没有可用真实缓存或实时抓取暂不可用。")
                st.markdown(
                    "<div class='rank-panel'><div class='rank-empty'>暂无可用真实缓存，简报当前仅能生成 EMPTY 数据说明。</div></div>",
                    unsafe_allow_html=True,
                )
            if portfolio_mode:
                render_compact_notice(
                    "作品集演示提示",
                    "简报正文会先做动作性表达检查；通过后才提供 Markdown 下载，适合用于项目展示和复盘记录。",
                    tone="success",
                )
            if data_status == "SAMPLE" and is_portfolio_brief_mode(brief_template_mode):
                render_compact_notice(
                    "SAMPLE 简报声明",
                    "当前作品集演示简报基于仓库内置合成样例数据生成，不代表真实行情。",
                    tone="warning",
                )
            render_brief_overview_cards(brief_data_context, observation_brief, brief_v2_forbidden_hits)
            render_brief_template_meta_cards(brief_metadata, brief_compliance, brief_template_mode)
            if include_theme_history_brief:
                render_compact_notice(
                    "Warehouse 主题历史摘要",
                    theme_history_brief_context.get("data_notice")
                    or "主题历史摘要只读读取已存在 warehouse；不会自动重建，也不会写 SQLite 或 CSV。",
                    tone="warning" if "SAMPLE" in str(theme_history_brief_context.get("data_notice", "")) else "info",
                )
                if theme_history_brief_context.get("history_brief_available"):
                    st.markdown("#### 主题历史摘要预览")
                    for point in build_theme_history_brief_points(theme_history_brief_context):
                        st.markdown(f"- {point}")
                st.caption(
                    f"主题历史摘要合规：{theme_history_brief_compliance.get('compliance_label', '--')} ｜ "
                    f"{theme_history_brief_compliance.get('compliance_reason', '')}"
                )
            if not brief_structure.get("is_valid"):
                render_compact_notice(
                    "Markdown 结构检查",
                    "；".join(brief_structure.get("warnings", [])) or "简报结构存在轻微缺失。",
                    tone="warning",
                )
            render_observation_brief_cards(observation_brief)
            render_brief_download(
                brief_markdown_v2,
                selected_snapshot_date or header_date,
                brief_v2_forbidden_hits,
                file_name=brief_file_name,
                label="下载新版 Markdown 简报",
            )

    with tab_rank:
        render_rank_tables(latest_df)
        if concept_assist_enabled and not concept_hotspots_df.empty:
            render_concept_hotspots(concept_hotspots_df, max_rows=10)

    with tab_data:
        render_theme_taxonomy_status(taxonomy, taxonomy_warnings, coverage_report, taxonomy_consistency)
        if st.checkbox("显示作品集演示与截图指南", value=False, key="show_demo_guide"):
            render_demo_walkthrough_cards(build_demo_walkthrough_steps())
            render_screenshot_checklist(build_screenshot_checklist())
            st.markdown(
                "- 推荐使用 SAMPLE 数据来源和作品集演示模式截图，保证可复现。\n"
                "- 截图指南文件：`docs/screenshots/SCREENSHOT_GUIDE.md`。\n"
                "- 截图时不要展示真实私有路径、`.env`、secrets 或个人真实缓存内容。"
            )
        render_data_trust_panel(
            data_status=data_status,
            status_note=status_note,
            latest_label=latest_label,
            latest_time=latest_status_time,
            market_status=market_status,
            sector_type=sector_type,
            display_mode=display_mode,
            theme_mode_label=theme_mode_label,
            snapshot_count=snapshot_count,
            captured_time_count=captured_time_count,
            selected_snapshot_date=selected_snapshot_date,
            quality_label=quality_label,
            data_source_label="SAMPLE synthetic CSV" if sample_mode else None,
        )
        st.markdown("#### 数据源说明")
        st.markdown(
            "- 第一版使用 AKShare 获取东方财富板块资金流排名数据。免费数据源可能受网络、上游接口和非交易时段影响。\n"
            "- 页面 rerun 时会按市场状态尝试抓取；抓取成功写入 CSV，失败则读取最近真实缓存。\n"
            "- 真实 CSV 路径：`data/ticks/sector_flow_YYYY-MM-DD.csv`。\n"
            "- 演示样例 CSV 路径：`sample_data/ticks/sector_flow_YYYY-MM-DD.csv`，这是合成数据，不代表真实行情。"
        )
        st.markdown("#### 数据来源模式")
        st.markdown(
            f"- 当前数据来源模式：`{data_source_mode}`。\n"
            "- LIVE：本轮成功抓取 AKShare 数据，并使用本轮快照。\n"
            "- CACHE：本轮抓取失败或处于非交易时段，展示最近一次真实 CSV 缓存。\n"
            "- HISTORY：真实 `data/ticks` 历史缓存回放，不代表实时行情。\n"
            "- SAMPLE：仓库内置合成 CSV 示例数据，只读展示，不代表真实行情，不会写入真实缓存。\n"
            "- DEMO：内存模拟 UI 数据，不写 CSV。\n"
            "- EMPTY：暂无可用真实缓存或样例数据。"
        )
        st.markdown("#### 当前数据状态证据")
        current_view_label = {
            "LIVE": "本轮 AKShare 抓取结果",
            "CACHE": "本地真实 CSV 缓存",
            "HISTORY": "本地历史 CSV 回放",
            "SAMPLE": "合成演示 CSV",
            "DEMO": "内存模拟数据",
            "EMPTY": "暂无可用数据",
        }.get(data_status, data_status)
        latest_collector_status = collector_audit_summary.get("latest_run_status") or "--"
        latest_collector_time = collector_audit_summary.get("latest_run_timestamp") or "--"
        latest_collector_message = collector_audit_summary.get("latest_message") or "--"
        st.markdown(
            f"- 当前视图状态：`{data_status}`（{current_view_label}）。\n"
            f"- 当前展示日期：`{selected_snapshot_date or '--'}`；当前展示时间点：`{latest_time or '--'}`。\n"
            f"- 本地真实缓存存在：`{'是' if real_cache_summary.get('real_cache_exists') else '否'}`；可用真实缓存：`{'是' if real_cache_summary.get('real_cache_available') else '否'}`。\n"
            f"- 真实缓存覆盖日期：`{real_cache_summary.get('date_count', 0)}` 天；快照文件数：`{real_cache_summary.get('snapshot_count', real_cache_summary.get('file_count', 0))}`。\n"
            f"- 最新 collector 状态：`{latest_collector_status}`；运行时间：`{latest_collector_time}`。\n"
            f"- collector 信息：`{latest_collector_message}`。"
        )
        st.caption("公开 Streamlit Cloud 环境通常没有本地真实缓存和 collector log，因此默认可使用 SAMPLE 合成演示数据；这不代表真实行情。")
        st.markdown("#### 历史快照回放")
        st.markdown(
            f"- 当前数据日期：`{selected_snapshot_date or '--'}`，视图状态：`{data_status}`。\n"
            "- HISTORY 表示历史回放，只读取所选日期本地 CSV 缓存，不代表实时行情。\n"
            "- 历史回放不会触发 AKShare 抓取，也不会写入 CSV。\n"
            "- EMPTY 表示暂无可用真实缓存，可等待正常抓取或启用 DEMO 进行 UI 测试。\n"
            "- 历史回放只用于观察已保存的资金流状态。"
        )
        st.markdown("#### 历史覆盖与回放证据")
        st.markdown(
            "- 历史证据层从已保存 CSV 快照中恢复文件哈希、schema fingerprint、provider/api/source 元数据、数据契约状态和 captured_time 覆盖。\n"
            "- 这些证据只用于解释数据 lineage、coverage 和 replay provenance，不代表实时行情，不做预测，也不构成投资建议。\n"
            "- REAL 与 SAMPLE 分开扫描；SAMPLE 证据仅来自 `sample_data/ticks` 合成演示数据。"
        )
        render_historical_evidence_summary_cards(real_history_summary, real_history_readiness, title="REAL 本地缓存历史证据")
        render_historical_evidence_summary_cards(sample_history_summary, sample_history_readiness, title="SAMPLE 样例历史证据")
        _render_requested_eligibility(
            "REAL", "data/ticks", real_history_readiness,
            title="REAL 历史可读性 vs Contract-Qualified Analytics",
        )
        _render_requested_eligibility(
            "SAMPLE", SAMPLE_DIR, sample_history_readiness,
            title="SAMPLE 历史可读性 vs Demo Analytics",
        )
        st.markdown("#### Qualified Evidence Accumulation")
        st.markdown(
            "- v3.18 将物理采集事件、预声明采集单元和 qualified acquisition event 分开审计。\n"
            "- 捕获次数不会自动等同于时间覆盖；同一采集单元内的后续捕获会标记为 additional capture。\n"
            "- 该面板只读现有 CSV 证据，不访问 AKShare，不写 `data/ticks`，也不写本地 warehouse。"
        )
        render_evidence_accumulation_summary_cards(
            real_evidence_accumulation,
            title="REAL Qualified Evidence Accumulation",
        )
        render_evidence_accumulation_summary_cards(
            sample_evidence_accumulation,
            title="SAMPLE Demo Evidence Accumulation",
        )
        with st.expander("查看 REAL captured_time 覆盖矩阵", expanded=show_debug_details):
            render_coverage_matrix(real_coverage_matrix_df, title="REAL captured_time 覆盖矩阵")
        with st.expander("查看 SAMPLE captured_time 覆盖矩阵", expanded=show_debug_details):
            render_coverage_matrix(sample_coverage_matrix_df, title="SAMPLE captured_time 覆盖矩阵")
        render_provider_semantics_panel(
            provider_registry_summary,
            primary_provider_contract,
            history_summary=real_history_summary,
            latest_diagnostic=collector_audit_summary,
        )
        st.markdown(
            "- Provider semantic contract 用于说明真实数据路径的语义边界；SAMPLE 仍是合成演示数据。\n"
            "- 当前 runtime policy 为 `primary_only`，不会因为其他 AKShare API 可用就自动替换主来源。\n"
            "- 相似 API 名称或相似列名不等于语义等价；候选来源必须先通过 comparability audit。"
        )
        render_snapshot_quality_cards(snapshot_quality_report)
        st.markdown("#### 本地真实缓存新鲜度")
        st.markdown(
            f"- 真实缓存可用：`{'是' if real_cache_summary.get('real_cache_available') else '否'}`。\n"
            f"- 真实缓存文件数：`{real_cache_summary.get('file_count', 0)}`；有效文件数：`{real_cache_summary.get('valid_file_count', 0)}`；可读日期数：`{real_cache_summary.get('date_count', 0)}`；总行数：`{real_cache_summary.get('row_count', 0)}`。\n"
            f"- 最新真实缓存日期：`{real_cache_summary.get('latest_snapshot_date') or '--'}`；最新时间点：`{real_cache_summary.get('latest_captured_time') or '--'}`；文件修改时间：`{real_cache_summary.get('latest_modified_time') or '--'}`。\n"
            f"- 来源：`{real_cache_summary.get('latest_source') or real_cache_summary.get('latest_provider') or '--'}`；data_mode：`{real_cache_summary.get('latest_data_mode') or '--'}`。\n"
            f"- 新鲜度状态：`{real_cache_summary.get('staleness_status') or 'unknown'}`；质量标签：`{real_cache_summary.get('quality_label') or '--'}`。\n"
            f"- 空文件数：`{real_cache_summary.get('empty_file_count', 0)}`；异常文件数：`{real_cache_summary.get('malformed_file_count', 0)}`。"
        )
        cache_warnings = real_cache_summary.get("warnings") or []
        audit_warnings = collector_audit_summary.get("warnings") or []
        if cache_warnings or audit_warnings:
            with st.expander("查看真实缓存 / 采集日志提示", expanded=False):
                for item in cache_warnings[:8]:
                    st.markdown(f"- {item}")
                for item in audit_warnings[:8]:
                    st.markdown(f"- {item}")
        render_snapshot_quality_notes(snapshot_quality_report)
        if int(snapshot_quality_report.get("local_file_count", 0) or 0) == 0:
            st.markdown(
                "<div class='concept-note'>当前暂无本地真实 CSV 缓存。可以使用 SAMPLE 演示数据体验功能，也可以手动运行 "
                "<code>python tools/collect_market_snapshot.py --dry-run</code> 或 "
                "<code>python tools/collect_market_snapshot.py</code> 采集一次真实快照。页面不会自动执行采集脚本。</div>",
                unsafe_allow_html=True,
            )
        with st.expander("查看 CSV 文件质量目录", expanded=show_debug_details):
            render_snapshot_catalog_table(
                snapshot_quality_report.get("local_catalog_df", pd.DataFrame()),
                title="本地真实缓存文件质量目录",
            )
            render_snapshot_catalog_table(
                snapshot_quality_report.get("sample_catalog_df", pd.DataFrame()),
                title="SAMPLE 样例数据文件质量目录",
            )
        st.markdown(
            "- `data/ticks` 是本地真实缓存目录，不提交 GitHub。\n"
            "- `sample_data/ticks` 是合成演示数据目录，可提交 GitHub，但不代表真实行情。\n"
            "- 数据质量面板只检查文件、字段、重复记录和基础数值，不做投资判断。"
        )
        render_warehouse_status_cards(warehouse_summary, warehouse_audit)
        render_warehouse_notes(warehouse_summary, warehouse_audit)
        st.markdown(
            "- CSV 仍是 source of truth；SQLite warehouse 只是可重建查询索引。\n"
            "- 没有 warehouse 时 app 仍然按 CSV 路径运行。\n"
            "- 页面不会自动重建 SQLite，也不会写入 SQLite 或 CSV。\n"
            "- 手动重建 SAMPLE 索引：`python tools/rebuild_local_warehouse.py --include-sample`。\n"
            "- 手动重建 LOCAL + SAMPLE 索引：`python tools/rebuild_local_warehouse.py --include-local --include-sample --clear`。"
        )
        if not warehouse_exists:
            st.markdown(
                "<div class='concept-note'>当前未创建本地 SQLite warehouse。可先运行 "
                "<code>python tools/rebuild_local_warehouse.py --include-sample --dry-run</code> "
                "检查样例目录，再运行 <code>python tools/rebuild_local_warehouse.py --include-sample</code> "
                "创建可重建索引。</div>",
                unsafe_allow_html=True,
            )
        with st.expander("查看 SQLite warehouse 可用日期", expanded=show_debug_details):
            render_warehouse_date_table(warehouse_dates_df)
        render_warehouse_explorer_summary_cards(warehouse_explorer_summary)
        render_warehouse_explorer_notes(
            "Warehouse Explorer 是只读历史查询面板，只查看已有 SQLite 索引中的 source_type、日期、时间点和板块样本。"
            "页面不会自动重建 warehouse，不会写入 SQLite，也不会访问 AKShare。"
        )
        if not warehouse_explorer_status.get("exists"):
            st.markdown(
                "<div class='concept-note'>Warehouse Explorer 当前不可用，因为本地 SQLite 尚未创建。"
                "可手动运行 <code>python tools/rebuild_local_warehouse.py --include-sample</code> "
                "创建 SAMPLE 查询索引；CSV 路径仍可正常使用。</div>",
                unsafe_allow_html=True,
            )
        with st.expander("查看 Warehouse source_type 汇总", expanded=show_debug_details):
            render_warehouse_explorer_table(
                warehouse_source_summary_df,
                title="Source Type 汇总",
                empty_message="暂无 warehouse source_type 汇总。",
            )
        with st.expander("查看 Warehouse 日期概览", expanded=show_debug_details):
            render_warehouse_explorer_table(
                warehouse_date_overview_df,
                title="日期概览",
                empty_message="暂无 warehouse 日期概览。",
            )
        with st.expander("查看 Warehouse captured_time 概览", expanded=False):
            render_warehouse_explorer_table(
                warehouse_captured_time_overview_df,
                title="Captured Time 概览",
                empty_message="暂无 warehouse 时间点概览。",
            )
        with st.expander("查询 Warehouse 板块样本（只读）", expanded=show_debug_details):
            explorer_source_options = ["ALL", "LOCAL", "SAMPLE"]
            explorer_source = st.selectbox("Explorer source_type", explorer_source_options, index=0, key="warehouse_explorer_source")
            filtered_dates = warehouse_date_overview_df.copy()
            if explorer_source != "ALL" and not filtered_dates.empty:
                filtered_dates = filtered_dates[filtered_dates["source_type"].eq(explorer_source)]
            date_options = ["ALL"] + sorted(filtered_dates.get("data_date", pd.Series(dtype=str)).dropna().astype(str).unique().tolist(), reverse=True)
            explorer_date = st.selectbox("Explorer data_date", date_options, index=0, key="warehouse_explorer_date")
            filtered_times = warehouse_captured_time_overview_df.copy()
            if explorer_source != "ALL" and not filtered_times.empty:
                filtered_times = filtered_times[filtered_times["source_type"].eq(explorer_source)]
            if explorer_date != "ALL" and not filtered_times.empty:
                filtered_times = filtered_times[filtered_times["data_date"].astype(str).eq(explorer_date)]
            time_options = ["ALL"] + sorted(filtered_times.get("captured_time", pd.Series(dtype=str)).dropna().astype(str).unique().tolist(), reverse=True)
            explorer_time = st.selectbox("Explorer captured_time", time_options, index=0, key="warehouse_explorer_time")
            explorer_top_n = st.selectbox("Explorer top_n", [10, 20, 50], index=1, key="warehouse_explorer_top_n")
            sample_conn = None
            sector_sample_df = pd.DataFrame()
            try:
                sample_conn, _ = load_warehouse_if_exists(warehouse_path)
                sector_sample_df = get_warehouse_sector_sample(
                    sample_conn,
                    source_type=None if explorer_source == "ALL" else explorer_source,
                    data_date=None if explorer_date == "ALL" else explorer_date,
                    captured_time=None if explorer_time == "ALL" else explorer_time,
                    top_n=int(explorer_top_n),
                )
            finally:
                safe_close_connection(sample_conn)
            render_warehouse_explorer_table(
                sector_sample_df,
                title="板块样本",
                empty_message="暂无符合条件的 warehouse 板块样本。",
                max_rows=int(explorer_top_n),
            )
        render_csv_warehouse_consistency_cards(csv_warehouse_consistency_report)
        render_warehouse_explorer_notes(csv_warehouse_consistency_text)
        st.markdown("#### 主题历史聚合说明")
        st.markdown(
            "- 主题历史聚合基于 warehouse 中已有的历史 sector flow 行，只做只读查询。\n"
            "- CSV 仍是 source of truth；warehouse 只是可重建索引。\n"
            "- 主题历史聚合使用 `config/theme_taxonomy.json` 和当前已有的主题口径：严格代表口径 / 代表口径 / 广度观察。\n"
            "- 主题历史图表包括净流入折线图、历史热力矩阵、最新主题表现柱状图和 compact 状态时间线。\n"
            "- 图表仅描述已导入 warehouse 的历史快照状态，不会访问网络，不会写 SQLite 或 CSV。\n"
            "- SAMPLE 主题历史仅用于公开演示，不代表真实行情。\n"
            "- 该功能只描述已保存的历史资金状态，不预测未来走势，不构成投资建议。\n"
            "- 页面不会自动重建 warehouse，也不会写 SQLite 或 CSV。"
        )
        with st.expander("查看历史回放与 SAMPLE 快照目录", expanded=show_debug_details):
            st.markdown("#### 真实缓存目录 data/ticks")
            render_snapshot_catalog_table(snapshot_catalog_df, title="历史回放快照目录")
            st.markdown("#### 演示样例目录 sample_data/ticks")
            st.markdown(
                "- `sample_data` 是可提交到 GitHub 的合成演示数据包，用于无网络或无真实缓存时体验完整页面。\n"
                "- SAMPLE 模式不会读取 `data/ticks`，不会触发 AKShare，也不会写入真实 CSV。"
            )
            render_snapshot_catalog_table(sample_catalog_df, title="SAMPLE 历史回放目录")
        render_theme_taxonomy_panel(taxonomy, taxonomy_warnings, taxonomy_consistency, taxonomy_definition_df)
        render_theme_taxonomy_audit_panel(taxonomy_audit_report)
        render_theme_coverage_panel(coverage_report, usage_report_df, overlap_warning_df)
        st.markdown("#### 概念资金流辅助")
        st.markdown(
            f"- 概念辅助状态：`{concept_data_status}`，{concept_status_note}。\n"
            f"- 概念缓存：{concept_cache_summary.get('concept_rows', 0)} 行 / "
            f"{concept_cache_summary.get('concept_unique_times', 0)} 个时间点 / "
            f"最新 {concept_cache_summary.get('latest_concept_time') or '--:--:--'}。\n"
            "- 概念资金流采用低频策略：手动刷新、无缓存或缓存超过 5 分钟时才尝试抓取。\n"
            "- 概念资金流只用于观察主题热度和内部分化，不与行业资金流直接相加。"
        )
        st.markdown("#### 主题库治理")
        st.markdown(
            f"- sector 映射表：{len(taxonomy_sector_map_df)} 行；概念关键词表：{len(taxonomy_keyword_df)} 行。\n"
            f"- watchlist / fund_profiles 一致性：`{taxonomy_consistency.get('consistency_label')}`。\n"
            "- 主题覆盖审计只读取当前 active CSV 快照，不触发 AKShare 抓取，也不会写入 CSV。\n"
            "- 覆盖率用于审计当前主题库对全市场板块的覆盖情况；由于主题库定位为基金观察池，覆盖率偏低不代表数据异常。\n"
            "- 主题库是轻量规则，用于基金主题观察，不等同于正式行业分类。"
        )
        st.markdown("#### 主题口径")
        st.markdown(
            "- 严格代表口径：只使用主题核心板块的精确匹配，最克制，适合默认观察。\n"
            "- 代表口径：优先使用核心板块，必要时使用近似板块补充。\n"
            "- 广度观察：聚合更多相关板块，用于观察主题热度，可能包含上下级重叠，不代表严格净流入。"
        )
        st.markdown("#### watchlist.json")
        st.markdown(
            "关注主题来自 `config/watchlist.json`，可以手动增删主题名称。配置缺失时会使用默认关注主题。"
        )
        st.markdown("#### fund_profiles.json")
        st.markdown(
            "持仓相关池来自 `config/fund_profiles.json` 的手动主题配置。它只表示你想观察的基金/ETF 与主题暴露关系，"
            "不读取真实账户，不代表真实基金持仓，也不预测基金净值。"
        )
        st.markdown("#### 基金/ETF 主题暴露模板说明")
        st.markdown(
            f"- 默认关注组合配置：`config/fund_profiles.json`。\n"
            f"- CSV 演示模板：`{SAMPLE_FUND_PROFILE_CSV}`。\n"
            "- CSV 只表达基金/ETF 与主题之间的暴露关系，不是账户持仓文件。\n"
            "- CSV 不包含真实份额、金额、成本、收益，也不会读取真实券商账户。\n"
            "- CSV 导入只用于页面展示和配置校验，不触发 AKShare，也不会写入 `data/ticks`。\n"
            "- 主题名应尽量匹配 `config/theme_taxonomy.json`；未注册主题会在校验面板提示。\n"
            "- 配置校验只解释主题暴露与当前主题资金状态，不产生买卖建议。"
        )
        st.markdown("#### 日内热点池")
        st.markdown(
            f"- 日内热点池基于本地 CSV 中同一交易日的行业资金流快照，当前可用主题快照时间点：{intraday_snapshot_count}。\n"
            "- 它只解释已经发生的日内资金流变化、排名变化和流入/流出持续性。\n"
            "- captured_time 少于 2 时不会判断异动，只显示等待更多快照的提示。\n"
            "- 日内热点不是未来走势预测，也不构成投资建议。"
        )
        st.markdown("#### 多日主题趋势")
        st.markdown(
            f"- 多日趋势基于本地 CSV 快照目录中的多个日期最后一个行业资金流快照，当前参与分析日期：{multi_day_date_count}。\n"
            f"- 当前多日趋势口径：`{multi_day_mode_label}`。\n"
            "- 多日趋势独立于当前选择的单日历史回放日期，不会触发 AKShare 抓取，也不会写入 CSV。\n"
            "- 它只解释已保存历史缓存中的主题资金状态变化，不预测未来走势，不构成投资建议。"
        )
        st.markdown("#### 观察简报")
        st.markdown(
            "- 观察简报整合当前主题雷达、日内热点、多日趋势、持仓相关池和主题覆盖审计。\n"
            "- 简报只复用页面已生成的结果，不触发 AKShare 抓取，也不会写入 CSV。\n"
            "- Markdown 下载会先做动作性表达检查；检查未通过时不提供下载。\n"
            "- 简报只解释已保存或已展示的资金流状态，不预测未来走势，不构成投资建议。"
        )
        st.markdown("#### 免责声明")
        st.markdown(
            "本项目仅用于学习研究和可视化展示。资金温度、主题雷达和分歧提示只描述已观察到的资金流状态，"
            "不提供交易功能，不预测未来走势，不构成投资建议。"
        )

    render_app_footer()


if __name__ == "__main__":
    main()
