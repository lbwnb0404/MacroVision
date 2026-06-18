"""概览页 — KPI 卡片网格 + 主趋势图 + 指标选择器"""
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, ctx, dcc, html
from loguru import logger

from dashboard.components.source_footer import make_source_footer
from data.data_service import get_data, get_indicator, load_indicators
from dashboard.components.event_annotations import add_event_lines

def layout():
    """概览页布局"""
    indicators = load_indicators()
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
        up_n = 0; down_n = 0; stable_n = 0
        for ind in categories[cat]:
            df = get_data(ind["id"])
            val = df["value"].iloc[-1] if not df.empty else "--"
            change = ""
            change_class = ""
            if len(df) >= 2:
                diff = df["value"].iloc[-1] - df["value"].iloc[-2]
                change = f"{diff:+.2f}"
                change_class = "positive" if diff > 0 else "negative" if diff < 0 else ""
                if diff > 0: up_n += 1
                elif diff < 0: down_n += 1
                else: stable_n += 1
            unit = ind.get("unit", "")
            cat_cards.append(html.Div(className="kpi-card glass", children=[
                html.Div(ind["name"], className="kpi-title"),
                html.Div(f"{val}{unit}", className="kpi-value"),
                html.Div(change, className=f"kpi-change {change_class}"),
                html.Div(id=f"spark-{ind['id']}", className="kpi-sparkline"),
            ]))
        # 分类概览卡：填充右侧空位，显示该分类的涨跌汇总
        total = up_n + down_n + stable_n
        if total > 0:
            trend_emoji = "📈" if up_n > down_n else "📉" if down_n > up_n else "➡️"
            cat_cards.append(html.Div(className="kpi-card category-overview", children=[
                html.Div(f"{cat}", className="kpi-title", style={"color": "#a1a1a6"}),
                html.Div(f"{trend_emoji} {up_n}↑ {down_n}↓", className="kpi-value", style={"fontSize": "1rem", "fontWeight": 400}),
                html.Div(f"共 {total} 项", className="kpi-change", style={"color": "#6e6e73"}),
            ]))
        card_sections.append(html.Div([
            html.H3(cat, style={"color": "#00d4aa", "margin": "1rem 0 0.5rem 0",
                                 "fontSize": "0.9rem", "letterSpacing": "0.05em"}),
            html.Div(children=cat_cards, className="kpi-grid"),
        ]))

    return html.Div([
        html.Div(className="status-bar", children=[
            html.Span("数据状态: 实时", className="status-badge"),
            html.Span("更新频率: 月/季", className="status-badge"),
            html.Span(f"指标总数: {len(indicators)}", className="status-badge"),
        ]),
        html.Div(className="page-header", children=[
            html.H1("宏观经济概览"),
            html.P("核心经济指标一览 | 数据来源: 实时数据"),
        ]),
        html.Div(id="kpi-grid", children=card_sections),
        html.Div(className="two-col", children=[
            html.Div(className="chart-container", children=[html.Div("近期变动摘要",className="chart-title"),html.Div(id="overview-changes")]),
            html.Div(className="chart-container", children=[html.Div("最新政策事件",className="chart-title"),html.Div(id="overview-events")]),
        ]),
        html.Div(className="chart-container", children=[
            html.Div([
                html.Span("选择指标: ", className="chart-title"),
                dcc.Dropdown(
                    id="overview-indicator-selector",
                    options=[{"label": ind["name"], "value": ind["id"]} for ind in load_indicators()],
                    value="cpi", clearable=False,
                    style={"width": 300, "display": "inline-block", "verticalAlign": "middle"},
                ),
            ]),
            html.Div(style={"display": "flex", "gap": "1rem", "flexWrap": "nowrap", "alignItems": "flex-start"}, children=[
                html.Div(style={"flex": "1", "minWidth": 0}, children=[
                    dcc.Graph(id="overview-trend-chart"),
                    html.Div(id="overview-source-footer"),
                ]),
                html.Div(id="overview-stats-panel", className="stats-panel"),
            ]),
        ]),
    ])

def register_callbacks(app):
    """注册概览页回调"""

    @app.callback(
        Output("overview-trend-chart", "figure"),
        Output("overview-source-footer", "children"),
        Input("overview-indicator-selector", "value"),
    )
    def update_trend(indicator_id: str):
    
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
        ref = ind.get("reference_line")
        if ref:
            fig.add_hline(y=ref, line_dash="dash", line_color="#f59e0b", opacity=0.5)
        fig = add_event_lines(fig, df)
        return fig, make_source_footer(indicator_id)

    # ── 近期变动摘要 ──
    @app.callback(
        Output("overview-changes", "children"),
        Input("global-poll", "n_intervals"),
    )
    def update_changes(_):
    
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

    # ── KPI Sparkline 迷你趋势线 ──
    spark_outputs = [Output(f"spark-{ind['id']}", "children") for ind in load_indicators()]

    @app.callback(spark_outputs, Input("global-poll", "n_intervals"))
    def update_sparklines(_):
        figs=[]
        for ind in load_indicators():
            df=get_data(ind["id"])
            if df.empty or len(df)<5:figs.append("");continue
            lat=df.tail(20)
            fig=go.Figure()
            fig.add_trace(go.Scatter(x=lat["date"],y=lat["value"],mode="lines",line=dict(color="rgba(0,113,227,0.4)",width=1.5),showlegend=False))
            fig.update_layout(template="plotly_dark",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",margin=dict(l=0,r=0,t=0,b=0),height=40,width=160,xaxis=dict(visible=False,showticklabels=False),yaxis=dict(visible=False,showticklabels=False))
            figs.append(dcc.Graph(figure=fig,config={"displayModeBar":False},style={"height":40,"width":160}))
        return figs

    # ── 统计面板 ──
    @app.callback(Output("overview-stats-panel","children"),Input("overview-indicator-selector","value"))
    def update_stats_panel(indicator_id):
        df=get_data(indicator_id)
        if df.empty or len(df)<2:return html.Div("数据加载中...",style={"color":"#6e6e73","fontSize":"0.85rem","padding":"1rem","textAlign":"center"})
        v=df["value"];l=v.iloc[-1];c=v.iloc[-1]-v.iloc[-2]
        return html.Div(className="stats-panel-inner",children=[html.Div("统计概览",className="stats-panel-title"),html.Div(style={"display":"flex","flexDirection":"column","gap":"0.5rem"},children=[
            html.Div([html.Span("最新值",className="stat-label"),html.Div(f"{l:.2f}",className="stat-value")]),
            html.Div([html.Span("月环比",className="stat-label"),html.Div(f"{c:+.2f}",className="stat-value stat-warn"if abs(c)>=5 else"stat-value")]),
            html.Div([html.Span("近1年均值",className="stat-label"),html.Div(f"{v.tail(12).mean():.2f}",className="stat-value")]),
            html.Div([html.Span("近1年最高",className="stat-label"),html.Div(f"{v.tail(12).max():.2f}",className="stat-value")]),
            html.Div([html.Span("近1年最低",className="stat-label"),html.Div(f"{v.tail(12).min():.2f}",className="stat-value")]),
            html.Div([html.Span("数据量",className="stat-label"),html.Div(f"{len(df)} 条",className="stat-value")])])])