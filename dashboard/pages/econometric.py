"""计量分析页 — VAR 模型 + 格兰杰因果检验 + 脉冲响应"""
import traceback

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html
from loguru import logger

from analytics.causality import granger_test
from analytics.var import fit_var, forecast_var, plot_irf
from data.data_service import get_data, get_indicator, load_indicators

_VAR_MODEL_CACHE = {}


def layout():
    """计量分析页布局"""
    ind_options = [{"label": ind["name"], "value": ind["id"]} for ind in load_indicators()]
    return html.Div([
        html.Div(className="page-header", children=[
            html.H1("计量分析"), html.P("VAR 向量自回归 + 格兰杰因果检验 + 脉冲响应")]),
        html.Div([
            html.Div([
                html.Label("内生变量（选择 2-4 个）", style={"color": "#9ca3af"}),
                dcc.Dropdown(id="var-vars", options=ind_options, multi=True,
                             value=["cpi", "m2", "pmi"], style={"width": "100%"}),
            ], style={"width": "45%", "display": "inline-block"}),
            html.Div([
                html.Label("最大滞后阶数", style={"color": "#9ca3af"}),
                dcc.Dropdown(id="var-lags", options=[{"label": str(i), "value": i} for i in [1, 2, 3, 4, 6]],
                             value=2, clearable=False, style={"width": 120}),
            ], style={"width": "15%", "display": "inline-block", "marginLeft": 20}),
            html.Button("运行 VAR", id="var-run-btn", n_clicks=0,
                        style={"marginLeft": 20, "padding": "8px 24px", "backgroundColor": "#00d4aa",
                               "color": "#0b0f19", "border": "none", "borderRadius": 4, "fontWeight": 600}),
        ], style={"marginBottom": 20}),
        # VAR 预测图
        html.Div(className="chart-container", children=[
            html.Div("VAR 联合预测", className="chart-title"),
            dcc.Graph(id="var-forecast-chart", style={"height": 350}),
        ]),
        # 脉冲响应
        html.Div(className="chart-container", children=[
            html.Div([
                html.Span("脉冲响应: ", style={"color": "#9ca3af", "marginRight": 10}),
                dcc.Dropdown(id="irf-impulse", options=ind_options, value="m2",
                             clearable=False, style={"width": 180, "display": "inline-block"}),
                html.Span(" → ", style={"margin": "0 10px"}),
                dcc.Dropdown(id="irf-response", options=ind_options, value="cpi",
                             clearable=False, style={"width": 180, "display": "inline-block"}),
            ], style={"marginBottom": 10}),
            dcc.Graph(id="irf-chart", style={"height": 350}),
        ]),
        # 格兰杰因果检验
        html.Div(className="chart-container", children=[
            html.Div([
                html.Span("格兰杰因果: ", style={"color": "#9ca3af", "marginRight": 10}),
                dcc.Dropdown(id="gc-x", options=ind_options, value="m2",
                             clearable=False, style={"width": 180, "display": "inline-block"}),
                html.Span(" → ", style={"margin": "0 10px"}),
                dcc.Dropdown(id="gc-y", options=ind_options, value="cpi",
                             clearable=False, style={"width": 180, "display": "inline-block"}),
                html.Button("检验", id="gc-run-btn", n_clicks=0,
                            style={"marginLeft": 10, "padding": "6px 16px",
                                   "backgroundColor": "#3b82f6", "color": "white",
                                   "border": "none", "borderRadius": 4}),
            ], style={"marginBottom": 10}),
            html.Div(id="gc-result"),
        ]),
    ])


def register_callbacks(app):
    # ── 变量数据状态 → 禁用不可用选项 ──
    @app.callback(
        [Output("var-vars", "options"),
         Output("var-vars", "value"),
         Output("irf-impulse", "options"),
         Output("irf-response", "options"),
         Output("gc-x", "options"),
         Output("gc-y", "options")],
        Input("var-vars", "id"),
    )
    def update_var_options(_):
        """检查每个变量的数据可用性，禁用数据不足的选项"""
        opts = []
        valid_first = []
        for ind in load_indicators():
            vid = ind["id"]
            df = get_data(vid)
            disabled = True
            reason = ""
            if df.empty:
                reason = "无数据"
            elif len(df) < 20:
                reason = f"仅{len(df)}行"
            elif df["value"].isna().sum() > 0:
                reason = "含缺失值"
            else:
                disabled = False
                valid_first.append(vid)
            label = ind["name"]
            if disabled:
                label += f" ⛔ {reason}"
            opts.append({"label": label, "value": vid, "disabled": disabled})
        # 默认选前 3 个有效变量
        default_vars = valid_first[:3] if len(valid_first) >= 3 else valid_first
        return opts, default_vars, opts, opts, opts, opts
    @app.callback(
        [Output("var-forecast-chart", "figure"), Output("irf-chart", "figure")],
        Input("var-run-btn", "n_clicks"),
        [Input("var-vars", "value"), Input("var-lags", "value")],
        prevent_initial_call=True,
    )
    def run_var(n_clicks, vars_selected, maxlags):
        """运行 VAR 模型并生成预测 + 脉冲响应图"""
        empty_fig = go.Figure()
        empty_fig.update_layout(template="plotly_dark", paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
        if not vars_selected or len(vars_selected) < 2:
            empty_fig.update_layout(title="请选择至少 2 个变量")
            return empty_fig, empty_fig

        # ── 变量数据质量检查 ──
        data_dict = {}
        errors = []
        for v in vars_selected:
            df = get_data(v)
            if df.empty:
                errors.append(f"「{v}」无可用数据")
                continue
            if len(df) < 20:
                ind = get_indicator(v)
                name = ind["name"] if ind else v
                errors.append(f"「{name}」数据不足 {len(df)} 行（需 ≥20 行）")
                continue
            nan_count = df["value"].isna().sum()
            if nan_count > 0:
                ind = get_indicator(v)
                name = ind["name"] if ind else v
                errors.append(f"「{name}」包含 {nan_count} 个缺失值")
                continue
            data_dict[v] = df
        if errors:
            msg = " | ".join(errors[:3])
            empty_fig.update_layout(title=f"变量检查: {msg}")
            return empty_fig, empty_fig

        try:
            combined = None
            for vid, df in data_dict.items():
                s = df.set_index("date")["value"].rename(vid)
                combined = s if combined is None else combined.join(s, how="inner")
            if combined is None or len(combined) < 10:
                return empty_fig, empty_fig
            model = fit_var(combined, maxlags=maxlags)
            if model is None:
                return empty_fig, empty_fig
            _VAR_MODEL_CACHE["model"] = model
            fcst = forecast_var(model, steps=12)
            fcst_fig = go.Figure()
            for col in fcst.columns:
                fcst_fig.add_trace(go.Scatter(
                    x=fcst.index, y=fcst[col], mode="lines+markers",
                    name=col, line=dict(width=2)))
            fcst_fig.update_layout(title="VAR 联合预测", template="plotly_dark",
                paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e", font=dict(color="#e5e7eb"),
                xaxis=dict(gridcolor="#2d3748"), yaxis=dict(gridcolor="#2d3748"))
            irf_fig = plot_irf(model, impulse=vars_selected[0], response=vars_selected[1])
            return fcst_fig, irf_fig
        except Exception as exc:
            logger.error(f"VAR 回调异常: {exc}\n{traceback.format_exc()}")
            empty_fig.update_layout(title=f"变量数据不足或模型不收敛，请尝试不同的变量组合")
            return empty_fig, empty_fig

    @app.callback(
        Output("gc-result", "children"),
        Input("gc-run-btn", "n_clicks"),
        [Input("gc-x", "value"), Input("gc-y", "value")],
        prevent_initial_call=True,
    )
    def run_granger(n_clicks, x, y):
        """运行格兰杰因果检验"""
        if not x or not y:
            return html.Div("请选择变量")
        df_x = get_data(x)
        df_y = get_data(y)
        if df_x.empty or df_y.empty:
            return html.Div("数据不足")
        combined = df_x.set_index("date")["value"].rename(x).to_frame().join(
            df_y.set_index("date")["value"].rename(y), how="inner")
        result = granger_test(x, y, combined, maxlags=[1, 2, 3, 4, 6])
        if result.empty:
            return html.Div("检验失败")
        table_rows = []
        for _, row in result.iterrows():
            table_rows.append(html.Tr([
                html.Td(str(row["lag"])), html.Td(f"{row['F-statistic']:.4f}"),
                html.Td(f"{row['p-value']:.4f}"),
                html.Td(row["结论"], style={"color": "#ef4444" if row["结论"] == "显著" else "#9ca3af"}),
            ]))
        return html.Table(
            className="forecast-table",
            children=[
                html.Thead(html.Tr([html.Th("滞后期"), html.Th("F 统计量"),
                                    html.Th("p 值"), html.Th("结论")])),
                html.Tbody(table_rows),
            ])
