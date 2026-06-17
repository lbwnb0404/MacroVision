"""可复用的来源标注组件 — 图表下方显示数据来源与时效状态

用法：
    from dashboard.components.source_footer import make_source_footer
    html.Div(id="some-source-footer")          # layout 占位
    # 回调中 return make_source_footer(indicator_id)
"""
from dash import html
from loguru import logger

from data.freshness import get_source_info


def make_source_footer(indicator_id: str) -> html.Div:
    """生成单个指标的来源标注条（来源名称 · 状态点 · 最新日期）

    Args:
        indicator_id: 指标 ID（如 "cpi"）

    Returns:
        渲染好的 html.Div，获取失败时显示"来源信息暂不可用"
    """
    try:
        info = get_source_info(indicator_id)

        # 状态点颜色
        status_dot_color = _STATUS_COLORS.get(info.status, "#6b7280")
        status_label = _STATUS_LABELS.get(info.status, "未知")

        # 最新日期
        date_str = info.latest_date or "暂无"

        # 来源名称
        source = info.source_label or "未知来源"

        return html.Div(
            className="source-footer",
            children=[
                html.Span(f"来源: {source}", className="source-footer-item"),
                html.Span(
                    html.Span(className="status-dot",
                              style={"backgroundColor": status_dot_color}),
                    className="source-footer-item",
                ),
                html.Span(f"状态: {status_label}", className="source-footer-item"),
                html.Span(f"最新: {date_str}", className="source-footer-item"),
            ],
        )
    except Exception as exc:
        logger.error(f"来源标注生成失败 indicator_id={indicator_id}: {exc}")
        return html.Div(
            "来源信息暂不可用",
            className="source-footer source-footer-error",
        )


def make_source_footer_static(source_label: str, status: str,
                              latest_date: str | None) -> html.Div:
    """生成静态来源标注（无需调用后端，供已有数据的场景使用）

    Args:
        source_label: 来源名称
        status: 数据状态键（fresh/stale/error/csv_fallback）
        latest_date: 最新数据日期字符串
    """
    status_dot_color = _STATUS_COLORS.get(status, "#6b7280")
    status_label = _STATUS_LABELS.get(status, "未知")
    date_str = latest_date or "暂无"
    source = source_label or "未知来源"

    return html.Div(
        className="source-footer",
        children=[
            html.Span(f"来源: {source}", className="source-footer-item"),
            html.Span(
                html.Span(className="status-dot",
                          style={"backgroundColor": status_dot_color}),
                className="source-footer-item",
            ),
            html.Span(f"状态: {status_label}", className="source-footer-item"),
            html.Span(f"最新: {date_str}", className="source-footer-item"),
        ],
    )


# ── 内部常量 ──

_STATUS_COLORS = {
    "fresh": "#00d4aa",
    "stale": "#f59e0b",
    "error": "#ef4444",
    "csv_fallback": "#6b7280",
    "pending": "#9ca3af",
    "unknown": "#6b7280",
}

_STATUS_LABELS = {
    "fresh": "新鲜",
    "stale": "过时",
    "error": "异常",
    "csv_fallback": "CSV 回退",
    "pending": "待更新",
    "unknown": "未知",
}
