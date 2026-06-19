"""计量分析页 — VAR 模型 + 格兰杰因果检验 + 脉冲响应"""
import traceback

import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, State, callback, dcc, html
from loguru import logger

from analytics.causality import granger_test
from analytics.var import fit_var, forecast_var, plot_irf
from data.data_service import get_data, get_indicator, load_indicators

_VAR_MODEL_CACHE = {}


def layout():
    """计量分析页布局"""
    return html.Div([
        html.Div(className="page-header", children=[
            html.H1("计量分析"), html.P("VAR 向量自回归 + 格兰杰因果检验 + 脉冲响应")]),
        html.Div([
            html.Div([
                html.Div("变量选择（按顺序选取 2-3 个）", className="chart-title",
                         style={"marginBottom": 10}),
                html.Div([
                    html.Span("变量 1", style={"color": "#9ca3af", "width": 60, "display": "inline-block"}),
                    dcc.Dropdown(id="var-1", placeholder="选择第一个变量", style={"width": 280, "display": "inline-block"}),
                ], style={"marginBottom": 8}),
                html.Div(id="var-2-container", children=[
                    html.Span("变量 2", style={"color": "#9ca3af", "width": 60, "display": "inline-block"}),
                    dcc.Dropdown(id="var-2", placeholder="选择第二个变量", style={"width": 280, "display": "inline-block"}),
                ], style={"display": "none", "marginBottom": 8}),
                html.Div(id="var-3-container", children=[
                    html.Span("变量 3", style={"color": "#9ca3af", "width": 60, "display": "inline-block"}),
                    dcc.Dropdown(id="var-3", placeholder="选择第三个变量（可选）", style={"width": 280, "display": "inline-block"}),
                ], style={"display": "none", "marginBottom": 8}),
            ], style={"width": "100%", "marginBottom": 12}),
            html.Div([
                html.Span("滞后阶数", style={"color": "#9ca3af", "marginRight": 10}),
                dcc.Dropdown(id="var-lags", options=[{"label": str(i), "value": i} for i in [1, 2, 3, 4, 6]],
                             value=2, clearable=False, style={"width": 100, "display": "inline-block"}),
                html.Button("运行 VAR", id="var-run-btn", n_clicks=0,
                            style={"marginLeft": 15, "padding": "8px 24px", "backgroundColor": "#00d4aa",
                                   "color": "#0b0f19", "border": "none", "borderRadius": 4, "fontWeight": 600,
                                   "display": "inline-block", "verticalAlign": "middle"}),
            ]),
        ], style={"marginBottom": 20}),
        html.P("VAR 模型自动选择最优滞后阶数 · 数据不足时对应变量自动禁用", style={"color": "var(--text-muted)", "fontSize": "0.78rem", "padding": "0.5rem 0"}),
        html.Div(className="chart-container", children=[
            html.Div("VAR 联合预测", className="chart-title"),
            dcc.Graph(id="var-forecast-chart", style={"height": 350}),
        ]),
        html.Div(className="chart-container", children=[
            html.Div([
                html.Span("脉冲响应: ", style={"color": "#9ca3af", "marginRight": 10}),
                dcc.Dropdown(id="irf-impulse", style={"width": 180, "display": "inline-block"}),
                html.Span(" → ", style={"margin": "0 10px"}),
                dcc.Dropdown(id="irf-response", style={"width": 180, "display": "inline-block"}),
            ], style={"marginBottom": 10}),
            dcc.Graph(id="irf-chart", style={"height": 350}),
        ]),
        html.Div(className="chart-container", children=[
            html.Div([
                html.Span("格兰杰因果: ", style={"color": "#9ca3af", "marginRight": 10}),
                dcc.Dropdown(id="gc-x", style={"width": 180, "display": "inline-block"}),
                html.Span(" → ", style={"margin": "0 10px"}),
                dcc.Dropdown(id="gc-y", style={"width": 180, "display": "inline-block"}),
                html.Button("检验", id="gc-run-btn", n_clicks=0,
                            style={"marginLeft": 10, "padding": "6px 16px", "backgroundColor": "#3b82f6",
                                   "color": "white", "border": "none", "borderRadius": 4}),
            ], style={"marginBottom": 10}),
            html.Div(id="gc-result"),
        ]),
        html.P("格兰杰因果检验检验的是统计上的预测能力，并非经济学意义上的因果关系", style={"color": "var(--text-muted)", "fontSize": "0.78rem", "padding": "0.5rem 0"}),
    ])



def register_callbacks(app):
    """注册计量分析页所有回调"""
    from dash import State

    def _build_available_options():
        """返回可用变量的选项列表，数据不足的标记为禁用"""
        opts = []
        for ind in load_indicators():
            vid = ind["id"]
            df = get_data(vid)
            disabled = False
            suffix = ""
            if df.empty:
                disabled = True; suffix = " ⛗ 无数据"
            elif len(df) < 20:
                disabled = True; suffix = f" ⛗ 仅{len(df)}行"
            elif df["value"].isna().sum() > 0:
                disabled = True; suffix = " ⛗ 含缺失值"
            opts.append({"label": ind["name"] + suffix, "value": vid, "disabled": disabled})
        return opts

    # 初始化所有下拉选项
    @app.callback(
        [Output("var-1", "options"), Output("irf-impulse", "options"),
         Output("irf-response", "options"), Output("gc-x", "options"), Output("gc-y", "options")],
        Input("var-1", "id"),
    )
    def init_opts(_):
        opts = _build_available_options()
        return opts, opts, opts, opts, opts

    # var-1 选中 → 显示 var-2，排除 var-1
    @app.callback(
        [Output("var-2-container", "style"), Output("var-2", "options"), Output("var-2", "value")],
        Input("var-1", "value"),
    )
    def show_var2(v1):
        if not v1:
            return {"display": "none"}, [], None
        opts = [o for o in _build_available_options() if o["value"] != v1]
        return {"display": "block", "marginBottom": 8}, opts, None

    # var-2 选中 → 显示 var-3
    @app.callback(
        [Output("var-3-container", "style"), Output("var-3", "options"), Output("var-3", "value")],
        Input("var-2", "value"),
        State("var-1", "value"),
    )
    def show_var3(v2, v1):
        if not v2:
            return {"display": "none"}, [], None
        excluded = [v for v in [v1, v2] if v]
        opts = [o for o in _build_available_options() if o["value"] not in excluded]
        return {"display": "block", "marginBottom": 8}, opts, None

    # 运行 VAR
    @app.callback(
        [Output("var-forecast-chart", "figure"), Output("irf-chart", "figure")],
        Input("var-run-btn", "n_clicks"),
        [State("var-1", "value"), State("var-2", "value"), State("var-3", "value"),
         State("var-lags", "value")],
        prevent_initial_call=True,
    )
    def run_var(n_clicks, v1, v2, v3, maxlags):
        ef = go.Figure(); ef.update_layout(template="plotly_dark", paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
        vs = [v for v in [v1, v2, v3] if v]
        if len(vs) < 2:
            ef.update_layout(title="请至少选择 2 个变量"); return ef, ef
        dd = {}
        for v in vs:
            df = get_data(v)
            if df.empty or len(df) < 20:
                ef.update_layout(title=f"「{v}」数据不足"); return ef, ef
            dd[v] = df
        try:
            import pandas as pd
            c = None
            for vid, df in dd.items():
                s = df.set_index("date")["value"].rename(vid).to_frame()
                c = s if c is None else c.join(s, how="inner")
            model = fit_var(c, maxlags=maxlags)
            _VAR_MODEL_CACHE["model"] = model
            _VAR_MODEL_CACHE["vars"] = vs
            fcst = forecast_var(model, steps=12)
            ff = go.Figure()
            for col in fcst.columns:
                ff.add_trace(go.Scatter(x=fcst.index, y=fcst[col], mode="lines+markers", name=col, line=dict(width=2)))
            ff.update_layout(title="VAR 联合预测", template="plotly_dark",
                paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e", font=dict(color="#e5e7eb"),
                xaxis=dict(gridcolor="#2d3748"), yaxis=dict(gridcolor="#2d3748"))
            irf_fig = plot_irf(model, impulse=vs[0], response=vs[1])
            return ff, irf_fig
        except Exception as exc:
            logger.error(f"VAR: {exc}\n{traceback.format_exc()}")
            ef.update_layout(title="变量数据不足或模型不收敛"); return ef, ef

    # 格兰杰因果检验
    @app.callback(
        Output("gc-result", "children"),
        Input("gc-run-btn", "n_clicks"),
        [State("gc-x", "value"), State("gc-y", "value")],
        prevent_initial_call=True,
    )
    def run_granger(n_clicks, x, y):
        if not x or not y or x == y:
            return html.Div("请选择两个不同的变量")
        dfx, dfy = get_data(x), get_data(y)
        if dfx.empty or dfy.empty:
            return html.Div("数据不可用")
        combined = dfx.set_index("date")["value"].to_frame(x).join(dfy.set_index("date")["value"].to_frame(y), how="inner")
        try:
            result = granger_test(x, y, combined, maxlags=[1, 2, 3, 4, 6])
            if result.empty:
                return html.Div("检验未能完成")
            rows = [html.Tr([html.Td(str(r["lag"])), html.Td(f"{r['F-statistic']:.4f}"),
                html.Td(f"{r['p-value']:.4f}"),
                html.Td(r["结论"], style={"color": "#ef4444" if r["结论"] == "显著" else "#9ca3af"})]) for _, r in result.iterrows()]
            return html.Table([html.Thead(html.Tr([html.Th("滞后期"), html.Th("F 统计量"), html.Th("p 值"), html.Th("结论")])), html.Tbody(rows)],
                style={"width": "100%", "borderCollapse": "collapse", "color": "#e5e7eb", "fontSize": ".85rem"})
        except Exception as exc:
            logger.error(f"Granger: {exc}"); return html.Div(f"检验失败: {exc}")
