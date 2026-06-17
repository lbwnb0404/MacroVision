"""数据源状态页 — 全局时效性汇总 + 各指标来源与状态明细
Phase 6: 数据透明度 × 时效性管理
"""
from dash import Input, Output, callback, dcc, html
from loguru import logger

from dashboard.components.source_footer import _STATUS_COLORS, _STATUS_LABELS
from data.freshness import get_freshness_summary


def layout():
    """数据源状态页布局：KPI 汇总 + 新鲜率进度条 + 明细表格"""
    return html.Div([
        html.Div(
            className="page-header",
            children=[
                html.H1("数据源状态"),
                html.P("各指标数据来源与时效性明细"),
            ],
        ),
        # 全局 KPI 卡片
        html.Div(id="datasource-kpis", className="kpi-grid"),
        # 新鲜率进度条
        html.Div(className="chart-container", children=[
            html.Div("全局新鲜率", className="chart-title"),
            html.Div(id="datasource-freshness-bar", className="freshness-bar"),
        ]),
        # 轮询触发器
        dcc.Interval(id="datasource-poll", interval=30_000),
        # 明细表格
        html.Div(className="chart-container", children=[
            html.Div("指标详情", className="chart-title"),
            html.Div(id="datasource-table"),
        ]),
    ])


def register_callbacks(app):
    """注册数据源页面回调"""

    @app.callback(
        [Output("datasource-kpis", "children"),
         Output("datasource-freshness-bar", "children"),
         Output("datasource-table", "children")],
        Input("datasource-poll", "n_intervals"),
    )
    def update_datasource(_):
        """轮询 → 更新全局 KPI + 新鲜率 + 表格"""
        try:
            summary = get_freshness_summary()
        except Exception as exc:
            logger.error(f"获取时效性汇总失败: {exc}")
            return _error_state()

        # ── KPI 卡片 ──
        kpi_cards = [
            _kpi("总指标数", f"{summary.total}", "kpi-card glass"),
            _kpi("新鲜", f"{summary.fresh}", "kpi-card glass",
                 border_color="rgba(0, 212, 170, 0.3)"),
            _kpi("过时", f"{summary.stale}", "kpi-card glass",
                 border_color="rgba(245, 158, 11, 0.3)"),
            _kpi("异常", f"{summary.error}", "kpi-card glass",
                 border_color="rgba(239, 68, 68, 0.3)"),
            _kpi("CSV 回退", f"{summary.csv_fallback}", "kpi-card glass",
                 border_color="rgba(107, 114, 128, 0.3)"),
            _kpi("健康度", summary.overall_health, "kpi-card glass",
                 border_color=_HEALTH_COLORS.get(summary.overall_health, "var(--border)")),
        ]

        # ── 新鲜率进度条 ──
        ratio = summary.fresh_ratio
        bar_color = "#00d4aa" if ratio >= 70 else "#f59e0b" if ratio >= 40 else "#ef4444"
        freshness_bar = html.Div([
            html.Div(
                className="freshness-bar-fill",
                style={"width": f"{ratio}%", "backgroundColor": bar_color},
            ),
            html.Span(f"{ratio}%", className="freshness-bar-label"),
        ])

        # ── 明细表格 ──
        rows = []
        for info in summary.indicators:
            dot_color = _STATUS_COLORS.get(info.status, "#6b7280")
            status_label = _STATUS_LABELS.get(info.status, "未知")
            rows.append(html.Tr([
                html.Td(info.indicator_id),
                html.Td(info.name),
                html.Td(info.source_label or "—"),
                html.Td(info.frequency),
                html.Td(info.latest_date or "—"),
                html.Td(f"{info.latest_value:.2f}" if info.latest_value is not None else "—"),
                html.Td(f"每月 {info.expected_day} 号" if info.expected_day else "—"),
                html.Td([
                    html.Span(className="status-dot",
                              style={"backgroundColor": dot_color,
                                     "display": "inline-block", "marginRight": 6}),
                    html.Span(status_label, style={"color": dot_color}),
                ]),
            ]))

        table = html.Div(
            html.Table(className="datasource-table", children=[
                html.Thead(html.Tr([
                    html.Th("ID"), html.Th("名称"), html.Th("来源"),
                    html.Th("频率"), html.Th("最新日期"), html.Th("最新值"),
                    html.Th("预计发布"), html.Th("状态"),
                ])),
                html.Tbody(rows),
            ]),
            style={"overflowX": "auto"},
        )

        return kpi_cards, freshness_bar, table


def _kpi(label: str, value: str, class_name: str, border_color: str | None = None) -> html.Div:
    """生成单个 KPI 卡片"""
    style = {"borderColor": border_color} if border_color else {}
    return html.Div(
        className=class_name,
        children=[
            html.Div(label, className="kpi-title"),
            html.Div(value, className="kpi-value"),
        ],
        style=style,
    )


def _error_state():
    """获取失败时的降级显示"""
    error_card = html.Div("数据加载失败，请查看日志", className="page-header")
    return [error_card], html.Div(), html.Div()


_HEALTH_COLORS = {
    "good": "rgba(0, 212, 170, 0.3)",
    "fair": "rgba(245, 158, 11, 0.3)",
    "poor": "rgba(239, 68, 68, 0.3)",
}
