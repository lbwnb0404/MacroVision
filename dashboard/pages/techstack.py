"""技术架构页 — 技术栈卡片 + Sankey 数据流 + 数据来源表格"""
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from data.data_service import get_indicator, load_indicators


def layout():
    """技术架构页布局"""
    indicators = load_indicators()
    rows = []
    for ind in indicators:
        src = ind.get("source_label", "CSV")
        freq = ind.get("frequency", "")
        live = ind.get("live", {}).get("source", "csv")
        status = "🟢 实时" if live == "akshare" else "🟡 日终" if live == "fred" else "⚪ 文件"
        rows.append(html.Tr([
            html.Td(ind.get("name", "")),
            html.Td(src),
            html.Td(freq),
            html.Td(status),
        ]))

    return html.Div([
        html.Div(className="page-header", children=[
            html.H1("技术架构"),
            html.P("MacroVision 全链路技术栈与数据流"),
        html.P("全链路 Python 实现 · 16 个经济指标 · 8 个分析页面 · 47 个测试用例", style={"color": "var(--text-muted)", "fontSize": "0.78rem", "marginTop": "0.25rem"}),
        ]),
        # 技术栈卡片
        html.Div(className="chart-container", children=[
            html.Div("技术栈", className="chart-title"),
            html.Div(className="health-grid", children=[
                _tech_card("Python", "Python 3.11+", "核心语言 · pandas/numpy/scipy"),
                _tech_card("Dash", "Dash + Plotly", "交互式仪表盘 · 暗色主题"),
                _tech_card("Prophet", "Prophet", "时序预测 · 中国节假日效应"),
                _tech_card("VAR", "VAR", "向量自回归 · 联合预测"),
                _tech_card("Granger", "格兰杰因果", "因果关系检验 · 滞后阶数"),
                _tech_card("SQLite", "SQLite", "持久缓存 · WAL 模式"),
                _tech_card("AKShare", "AKShare", "中国宏观数据实时接口"),
                _tech_card("Scheduler", "APScheduler", "后台定时刷新缓存"),
            ]),
        ]),
        # Sankey 数据流图
        html.Div(className="chart-container", children=[
            html.Div("数据流架构", className="chart-title"),
            dcc.Graph(id="sankey-chart", figure=_build_sankey(), style={"height": 300}),
        ]),
        # 数据来源表格
        html.Div(className="chart-container", children=[
            html.Div("数据来源（16 个指标）", className="chart-title"),
            html.Div(style={"overflowX": "auto"}, children=html.Table(
                className="forecast-table",
                children=[
                    html.Thead(html.Tr([
                        html.Th("指标名称"), html.Th("数据来源"),
                        html.Th("更新频率"), html.Th("状态"),
                    ])),
                    html.Tbody(rows),
                ])),
        ]),
    ])


def _tech_card(label: str, title: str, desc: str):
    """技术栈卡片"""
    return html.Div(className="health-card", style={"textAlign": "center", "padding": "1rem"}, children=[
        html.Div(label, style={"fontWeight": 700, "fontSize": "0.75rem", "color": "#00d4aa",
                                "letterSpacing": "0.05em", "marginBottom": "0.3rem",
                                "padding": "2px 10px", "display": "inline-block",
                                "border": "1px solid rgba(0,212,170,0.2)", "borderRadius": 4}),
        html.Div(title, style={"fontWeight": 600, "fontSize": "0.9rem", "color": "#e5e7eb"}),
        html.Div(desc, style={"fontSize": "0.75rem", "color": "#9ca3af", "marginTop": "0.2rem"}),
    ])


def _build_sankey() -> go.Figure:
    """数据流 Sankey 图"""
    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15, thickness=20, line=dict(color="#2d3748", width=0.5),
            label=["AKShare", "FRED API", "CSV 文件", "Fetcher 层", "SQLite 缓存", "DataService", "Dashboard"],
            color=["#00d4aa", "#3b82f6", "#9ca3af", "#1a1f2e", "#f59e0b", "#1a1f2e", "#1a1f2e"],
        ),
        link=dict(
            source=[0, 1, 2, 3, 3, 4, 5],
            target=[3, 3, 3, 4, 5, 5, 6],
            value=[8, 1, 7, 9, 7, 9, 16],
            color=["rgba(0,212,170,0.3)", "rgba(59,130,246,0.3)", "rgba(156,163,175,0.3)",
                   "rgba(26,31,46,0.3)", "rgba(26,31,46,0.3)",
                   "rgba(245,158,11,0.3)", "rgba(26,31,46,0.3)"],
        ),
    )])
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
        font=dict(color="#e5e7eb", size=11), margin=dict(l=20, r=20, t=10, b=10),
    )
    return fig


def register_callbacks(app):
    """技术架构页（无交互回调）"""
    pass
