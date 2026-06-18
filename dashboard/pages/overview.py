"""概览页 — KPI 卡片网格 + 主趋势图 + 指标选择器"""
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, ctx, dcc, html
from loguru import logger

from dashboard.components.source_footer import make_source_footer
from data.data_service import get_all_data, get_data, get_indicator, load_indicators
from dashboard.components.event_annotations import add_event_lines


def layout():
    """概览页布局：KPI 卡片（按分类分组）+ 趋势图"""
    indicators = load_indicators()
    # 按分类分组
    categories = {}
    category_order = ["价格类", "货币类", "实体类", "消费类", "贸易类", "就业类", "投资类", "其他"]
    for ind in indicators:
        cat = ind.get("category", "其他")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(ind)

    card_sections = []
    for cat in category_order:
        if cat not in categories:
            continue
        cat_cards = []
        for ind in categories[cat]:
            df = get_data(ind["id"])
            val = df["value"].iloc[-1] if not df.empty else "--"
            change = ""
            change_class = ""
            if len(df) >= 2:
                diff = df["value"].iloc[-1] - df["value"].iloc[-2]
                change = f"{diff:+.2f}"
                change_class = "positive" if diff > 0 else "negative" if diff < 0 else ""
            unit = ind.get("unit", "")
            cat_cards.append(html.Div(className="kpi-card glass", children=[
                html.Div(ind["name"], className="kpi-title"),
                html.Div(f"{val}{unit}", className="kpi-value"),
                html.Div(change, className=f"kpi-change {change_class}"),
            ]))
        card_sections.append(html.Div([
            html.H3(cat, style={"color": "#00d4aa", "margin": "1rem 0 0.5rem 0",
                                 "fontSize": "0.9rem", "letterSpacing": "0.05em"}),
            html.Div(children=cat_cards, className="kpi-grid"),
        ]))

    return html.Div([
        # 顶部状态栏
        html.Div(className="status-bar", children=[
            html.Span("数据状态: 实时", className="status-badge"),
            html.Span("更新频率: 月/季", className="status-badge"),
            html.Span(f"指标总数: {len(indicators)}", className="status-badge"),
        ]),
        # 页面标题
        html.Div(className="page-header", children=[
            html.H1("宏观经济概览"),
            html.P("核心经济指标一览 | 数据来源: 实时数据"),
        ]),
        # KPI 卡片网格（按分类分组）
        html.Div(id="kpi-grid", children=card_sections),
        # 近期变动摘要
        html.Div(className="chart-container", style={"marginBottom": "0.75rem"}, children=[
            html.Div("近期变动摘要", className="chart-title"),
            html.Div(id="overview-changes"),
        ]),
        # 最新政策事件
        html.Div(className="chart-container", style={"marginBottom": "0.75rem"}, children=[
            html.Div("最新政策事件", className="chart-title"),
            html.Div(id="overview-events"),
        ]),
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
            line=dict(color="#00d4aa", width=2,
                      shape="hv" if indicator_id in ("lpr_1y", "lpr_5y") else "linear"),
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
        # 叠加政策事件标注
        fig = add_event_lines(fig, df)
        return fig, make_source_footer(indicator_id)

    # ── 近期变动摘要 ──
    @app.callback(
        Output("overview-changes", "children"),
        Input("global-poll", "n_intervals"),
    )
    def update_changes(_):
        """计算各指标最新环比变动"""
        from data.data_service import load_indicators, get_data
        items = []
        for ind in load_indicators()[:12]:
            df = get_data(ind["id"])
            if len(df) < 2:
                continue
            val = df["value"].iloc[-1]
            prev = df["value"].iloc[-2]
            diff = val - prev
            arrow = "↑" if diff > 0 else "↓" if diff < 0 else "→"
            color = "#00d4aa" if diff > 0 else "#ef4444" if diff < 0 else "#9ca3af"
            items.append(html.Span(f"{arrow} {ind['name']} {abs(diff):.2f}",
                         style={"color": color, "fontSize": "0.8rem", "marginRight": 16}))
        return html.Div(items)

    # ── 最新政策事件 ──
    @app.callback(
        Output("overview-events", "children"),
        Input("global-poll", "n_intervals"),
    )
    def update_events(_):
        """展示最近 5 条政策事件"""
        try:
            from data.events.event_loader import load_events
            df = load_events()
            if df.empty:
                return "暂无事件数据"
            items = []
            for _, row in df.head(5).iterrows():
                d = row["date"].date() if hasattr(row["date"], "date") else str(row["date"])[:10]
                items.append(html.Li(f"[{d}] {row['title']}",
                              style={"color": "#e5e7eb", "fontSize": "0.85rem", "marginBottom": 4}))
            return html.Ul(items, style={"listStyle": "none", "padding": 0})
        except Exception:
            return "事件加载失败"