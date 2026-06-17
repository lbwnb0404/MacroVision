"""政策事件标注工具 — 在 Plotly 图上叠加垂直线标记

用法：
    from dashboard.components.event_annotations import add_event_lines
    fig = add_event_lines(fig, indicator_id, df)
"""
import pandas as pd
import plotly.graph_objects as go
from loguru import logger

from data.events.event_loader import load_events

# 事件类型 → 颜色映射
_EVENT_COLORS = {
    "lpr_adjust": "#0071e3",    # 货币 — 蓝
    "rrr_cut": "#0071e3",        # 货币 — 蓝
    "real_estate": "#ff9f0a",    # 监管 — 橙
    "special_bond": "#34c759",   # 财政 — 绿
}

_EVENT_LABELS = {
    "lpr_adjust": "货币",
    "rrr_cut": "货币",
    "real_estate": "监管",
    "special_bond": "财政",
}


def add_event_lines(fig: go.Figure, df: pd.DataFrame) -> go.Figure:
    """在趋势图上叠加政策事件垂直线

    Args:
        fig: 已绘制的 Plotly Figure
        df: 指标数据 DataFrame（含 date 列），用于确定时间范围

    Returns:
        添加了事件标注的 Figure
    """
    try:
        events = load_events()
    except Exception as exc:
        logger.warning(f"加载政策事件失败: {exc}")
        return fig

    if events.empty or df.empty:
        return fig

    # 确定时间范围
    start_date = df["date"].min()
    end_date = df["date"].max()

    # 过滤时间范围内的事件
    events["date"] = pd.to_datetime(events["date"])
    mask = (events["date"] >= pd.Timestamp(start_date)) & (events["date"] <= pd.Timestamp(end_date))
    filtered = events[mask]

    if filtered.empty:
        return fig

    for _, event in filtered.iterrows():
        color = _EVENT_COLORS.get(event["event_type"], "#6e6e73")
        label = _EVENT_LABELS.get(event["event_type"], "其他")
        title = event.get("title", "")
        desc = event.get("description", "")
        hover_text = f"<b>{title}</b><br>{desc}<br><span style='color:{color}'>{label}</span>"

        fig.add_vline(
            x=pd.Timestamp(event["date"]),
            line_color=color,
            line_width=1.5,
            line_dash="dash",
            opacity=0.6,
            annotation_text=label,
            annotation_position="top left",
            annotation_font_size=9,
            annotation_font_color=color,
            name=f"事件: {title}",
        )
        # 添加不可见 hover trace 用于显示详细信息
        fig.add_trace(go.Scatter(
            x=[event["date"]],
            y=[None],
            mode="markers",
            marker=dict(size=8, color=color, symbol="line-ns-open"),
            name=f"{label}: {title}",
            hovertext=hover_text,
            hoverinfo="text",
            showlegend=False,
        ))

    return fig
