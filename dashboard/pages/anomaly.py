"""异常检测页 — 异常点标注趋势图 + 健康度矩阵"""
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from analytics.detectors import detect_3sigma, detect_iqr, health_score
from dashboard.components.source_footer import make_source_footer
from data.data_service import get_data, get_indicator, load_indicators


def layout():
    """异常检测页布局"""
    return html.Div([
        html.Div(
            className="page-header",
            children=[
                html.H1("异常检测"),
                html.P("3σ / IQR 异常点识别与健康度评估"),
        html.P("异常点由 3σ 和 IQR 两种方法联合标记 · 健康度评分基于全量历史数据计算", style={"color": "var(--text-muted)", "fontSize": "0.78rem", "padding": "0.5rem 0"}),
            ],
        ),
        html.Div([
            html.Span("选择指标: ", style={"color": "#9ca3af", "marginRight": 10}),
            dcc.Dropdown(
                id="anomaly-indicator-selector",
                options=[{"label": ind["name"], "value": ind["id"]} for ind in load_indicators()],
                value="cpi",
                clearable=False,
                style={"width": 350, "display": "inline-block"},
            ),
        ], style={"marginBottom": 20}),
        # 异常标注趋势图
        html.Div(
            className="chart-container",
            children=[
                html.Div("异常点标注（3σ + IQR）", className="chart-title"),
                dcc.Graph(id="anomaly-chart", style={"height": 400}),
                html.Div(id="anomaly-source-footer"),
            ],
        ),
        # 健康度矩阵
        html.Div(
            className="chart-container",
            children=[
                html.Div("指标健康度矩阵", className="chart-title"),
                html.Div(id="anomaly-health-matrix", className="health-matrix"),
            ],
        ),
    ])


def register_callbacks(app):
    """注册异常检测回调"""

    @app.callback(
        [Output("anomaly-chart", "figure"),
         Output("anomaly-health-matrix", "children"),
         Output("anomaly-source-footer", "children")],
        Input("anomaly-indicator-selector", "value"),
    )
    def update_anomaly(indicator_id: str):
        """选择指标 → 异常标注图 + 健康度 + 来源标注"""
        df = get_data(indicator_id)
        ind = get_indicator(indicator_id)
        name = ind["name"] if ind else indicator_id

        if df.empty:
            return go.Figure(), html.Div("无数据"), make_source_footer(indicator_id)

        sigma_result = detect_3sigma(df)
        iqr_result = detect_iqr(df)

        # 合并异常标记
        df_plot = df.copy()
        df_plot["is_3sigma"] = sigma_result["is_anomaly"]
        df_plot["is_iqr"] = iqr_result["is_anomaly"]

        # 绘图
        fig = go.Figure()
        # 正常点
        fig.add_trace(go.Scatter(
            x=df_plot["date"], y=df_plot["value"],
            mode="lines+markers",
            name=name,
            line=dict(color="#00d4aa", width=2),
            marker=dict(size=5, color="#00d4aa"),
        ))
        # 3σ 异常点
        sigma_pts = df_plot[df_plot["is_3sigma"]]
        if not sigma_pts.empty:
            fig.add_trace(go.Scatter(
                x=sigma_pts["date"], y=sigma_pts["value"],
                mode="markers",
                name="3σ 异常",
                marker=dict(size=12, color="#f59e0b", symbol="circle-open",
                            line=dict(width=2, color="#f59e0b")),
            ))
        # IQR 异常点
        iqr_pts = df_plot[df_plot["is_iqr"]]
        if not iqr_pts.empty:
            fig.add_trace(go.Scatter(
                x=iqr_pts["date"], y=iqr_pts["value"],
                mode="markers",
                name="IQR 异常",
                marker=dict(size=12, color="#ef4444", symbol="x",
                            line=dict(width=2, color="#ef4444")),
            ))

        fig.update_layout(
            title=f"{name} — 异常检测结果",
            template="plotly_dark",
            paper_bgcolor="#1a1f2e",
            plot_bgcolor="#1a1f2e",
            font=dict(color="#e5e7eb"),
            xaxis=dict(title="日期", gridcolor="#2d3748"),
            yaxis=dict(title=ind.get("unit", ""), gridcolor="#2d3748"),
            margin=dict(l=40, r=20, t=40, b=40),
            hovermode="x unified",
            legend=dict(orientation="h", y=1.1),
        )

        # 健康度矩阵（全量指标）
        matrix = _build_health_matrix()
        return fig, matrix, make_source_footer(indicator_id)


def _build_health_matrix():
    """计算所有指标的健康度并生成矩阵卡片"""
    indicators = load_indicators()
    cards = []
    for ind in indicators:
        df = get_data(ind["id"])
        if df.empty:
            continue
        score = health_score(df)
        # 根据分数确定颜色
        if score >= 90:
            color_class = "health-good"
        elif score >= 70:
            color_class = "health-warn"
        else:
            color_class = "health-bad"

        cards.append(
            html.Div(
                className=f"health-card {color_class}",
                children=[
                    html.Div(ind["name"], className="health-name"),
                    html.Div(f"{score:.0f}", className="health-score"),
                    html.Div("/ 100", className="health-max"),
                ],
            )
        )

    return html.Div(
        className="health-grid",
        children=cards,
    )
