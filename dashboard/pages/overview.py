"""概览页 — KPI 卡片网格 + 主趋势图 + 指标选择器"""
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from dashboard.components.source_footer import make_source_footer
from data.data_service import get_all_data, get_data, get_indicator, load_indicators


def layout():
    """概览页布局：KPI 卡片 + 趋势图"""
    indicators = load_indicators()[:6]
    cards = []
    for ind in indicators:
        df = get_data(ind["id"])
        val = df["value"].iloc[-1] if not df.empty else "--"
        change = ""
        change_class = ""
        if len(df) >= 2:
            diff = df["value"].iloc[-1] - df["value"].iloc[-2]
            change = f"{diff:+.2f}"
            change_class = "positive" if diff > 0 else "negative" if diff < 0 else ""
        unit = ind.get("unit", "")
        cards.append(
            html.Div(
                className="kpi-card glass",
                children=[
                    html.Div(ind["name"], className="kpi-title"),
                    html.Div(f"{val}{unit}", className="kpi-value"),
                    html.Div(change, className=f"kpi-change {change_class}"),
                ],
            )
        )

    return html.Div([
        # 顶部状态栏
        html.Div(
            className="status-bar",
            children=[
                html.Span("数据状态: 示例数据", className="status-badge"),
                html.Span("更新频率: 月/季", className="status-badge"),
                html.Span(f"指标总数: {len(load_indicators())}", className="status-badge"),
            ],
        ),
        # 页面标题
        html.Div(
            className="page-header",
            children=[
                html.H1("宏观经济概览"),
                html.P("核心经济指标一览 | 数据来源: 示例数据"),
            ],
        ),
        # KPI 卡片网格
        html.Div(
            id="kpi-grid",
            children=cards,
            className="kpi-grid",
        ),
        # 指标选择器 + 趋势图
        html.Div(
            className="chart-container",
            children=[
                html.Div([
                    html.Span("选择指标: ", className="chart-title"),
                    dcc.Dropdown(
                        id="overview-indicator-selector",
                        options=[
                            {"label": ind["name"], "value": ind["id"]}
                            for ind in load_indicators()
                        ],
                        value="cpi",
                        clearable=False,
                        style={"width": 300, "display": "inline-block", "verticalAlign": "middle"},
                    ),
                ]),
                dcc.Graph(id="overview-trend-chart"),
                html.Div(id="overview-source-footer"),
            ],
        ),
    ])


def register_callbacks(app):
    """注册概览页回调"""

    @app.callback(
        Output("overview-trend-chart", "figure"),
        Output("overview-source-footer", "children"),
        Input("overview-indicator-selector", "value"),
    )
    def update_trend(indicator_id: str):
        """指标选择 → 更新趋势图 + 来源标注"""
        df = get_data(indicator_id)
        ind = get_indicator(indicator_id)
        name = ind["name"] if ind else indicator_id

        if df.empty:
            return go.Figure(), make_source_footer(indicator_id)

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df["date"], y=df["value"],
            mode="lines+markers",
            name=name,
            line=dict(color="#00d4aa", width=2),
            marker=dict(size=4, color="#00d4aa"),
        ))
        fig.update_layout(
            title=f"{name} 趋势",
            template="plotly_dark",
            paper_bgcolor="#1a1f2e",
            plot_bgcolor="#1a1f2e",
            font=dict(color="#e5e7eb"),
            xaxis=dict(title="日期", gridcolor="#2d3748"),
            yaxis=dict(title=ind.get("unit", ""), gridcolor="#2d3748"),
            margin=dict(l=40, r=20, t=40, b=40),
            hovermode="x unified",
        )
        # 参考线
        ref = ind.get("reference_line")
        if ref:
            fig.add_hline(y=ref, line_dash="dash", line_color="#f59e0b", opacity=0.5)
        return fig, make_source_footer(indicator_id)
