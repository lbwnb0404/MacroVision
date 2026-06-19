"""指标对比页 — 多选叠加图 + 滚动相关性热力图"""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from analytics.descriptors import correlation_matrix
from dashboard.components.source_footer import make_source_footer
from data.data_service import get_data, get_indicator, load_indicators


def layout():
    """对比页布局"""
    all_options = [{"label": ind["name"], "value": ind["id"]} for ind in load_indicators()]
    return html.Div([
        html.Div(className="page-header", children=[
            html.H1("指标对比"),
            html.P("多指标叠加对比与滚动相关性分析"),
        ]),
        html.P("选择多个指标进行叠加对比 · 注意各指标量纲不同时请比较变化趋势而非绝对值", style={"color": "var(--text-muted)", "fontSize": "0.78rem", "padding": "0.5rem 0"}),
        html.Div([
            html.Span("选择指标 (可多选): ", style={"color": "#9ca3af", "marginRight": 10}),
            dcc.Dropdown(
                id="compare-indicator-selector",
                options=all_options,
                value=["cpi", "ppi", "pmi", "m2"],
                multi=True,
                style={"width": 500, "display": "inline-block"},
            ),
        ], style={"marginBottom": 20}),
        # 叠加趋势图
        html.Div(
            className="chart-container",
            children=[
                html.Div("叠加趋势对比", className="chart-title"),
                dcc.Graph(id="compare-overlay-chart", style={"height": 400}),
                html.Div(id="compare-source-footer"),
            ],
        ),
        # 相关性热力图
        html.Div(
            className="chart-container",
            children=[
                html.Div("相关性热力图", className="chart-title"),
                dcc.Graph(id="compare-heatmap", style={"height": 400}),
            ],
        ),
    ])


# 颜色调色板
_COLORS = ["#00d4aa", "#f59e0b", "#ef4444", "#3b82f6", "#a855f7", "#ec4899", "#14b8a6", "#f97316", "#84cc16", "#06b6d4"]


def register_callbacks(app):
    """注册对比页回调"""

    @app.callback(
        [Output("compare-overlay-chart", "figure"),
         Output("compare-heatmap", "figure"),
         Output("compare-source-footer", "children")],
        Input("compare-indicator-selector", "value"),
    )
    def update_compare(selected_ids):
        """多选指标 → 叠加图 + 相关性热力图 + 来源标注"""
        if not selected_ids:
            return go.Figure(), go.Figure(), html.Div()

        # 叠加趋势图
        overlay_fig = go.Figure()
        color_idx = 0
        for ind_id in selected_ids:
            df = get_data(ind_id)
            ind = get_indicator(ind_id)
            if df.empty:
                continue
            name = ind["name"] if ind else ind_id
            overlay_fig.add_trace(go.Scatter(
                x=df["date"], y=df["value"],
                mode="lines",
                name=name,
                line=dict(color=_COLORS[color_idx % len(_COLORS)], width=2),
            ))
            color_idx += 1

        overlay_fig.update_layout(
            title="多指标趋势对比",
            template="plotly_dark",
            paper_bgcolor="#1a1f2e",
            plot_bgcolor="#1a1f2e",
            font=dict(color="#e5e7eb"),
            xaxis=dict(title="日期", gridcolor="#2d3748"),
            yaxis=dict(title="数值", gridcolor="#2d3748"),
            margin=dict(l=40, r=20, t=40, b=40),
            hovermode="x unified",
            legend=dict(orientation="h", y=1.1),
        )

        # 相关性热力图
        data_dict = {}
        for ind_id in selected_ids:
            df = get_data(ind_id)
            if not df.empty:
                data_dict[ind_id] = df

        if len(data_dict) < 2:
            heat_fig = go.Figure()
            heat_fig.update_layout(
                title="请选择至少 2 个指标查看相关性",
                template="plotly_dark",
                paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
                font=dict(color="#9ca3af"),
            )
            return overlay_fig, heat_fig, make_source_footer(selected_ids[0])

        corr = correlation_matrix(data_dict)
        if corr.empty:
            heat_fig = go.Figure()
            heat_fig.update_layout(
                title="无重叠时间范围",
                template="plotly_dark",
                paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
            )
            return overlay_fig, heat_fig, make_source_footer(selected_ids[0])

        # 用指标中文名做标签
        labels = {}
        for ind_id in corr.columns:
            ind = get_indicator(ind_id)
            labels[ind_id] = ind["name"] if ind else ind_id
        corr = corr.rename(index=labels, columns=labels)

        heat_fig = px.imshow(
            corr,
            text_auto=".2f",
            color_continuous_scale=["#ef4444", "#1a1f2e", "#00d4aa"],
            aspect="auto",
            zmin=-1, zmax=1,
        )
        heat_fig.update_layout(
            title="指标相关性矩阵",
            template="plotly_dark",
            paper_bgcolor="#1a1f2e",
            plot_bgcolor="#1a1f2e",
            font=dict(color="#e5e7eb", size=10),
            margin=dict(l=100, r=40, t=40, b=100),
            coloraxis_colorbar=dict(
                title="相关系数",
                tickvals=[-1, -0.5, 0, 0.5, 1],
            ),
        )
        return overlay_fig, heat_fig, make_source_footer(selected_ids[0])
