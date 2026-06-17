"""预测中心页 — Prophet 分解四图联动 + 预测数值表"""
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, dcc, html
from prophet import Prophet

from analytics.forecasters import _detect_freq, _HOLIDAYS_DF
from dashboard.components.source_footer import make_source_footer
from data.data_service import get_data, get_indicator, load_indicators


def layout():
    """预测中心布局"""
    return html.Div([
        html.Div(className="page-header", children=[
            html.H1("预测中心"), html.P("Prophet 时间序列预测与分解"),
        ]),
        html.Div([
            html.Span("选择指标: ", style={"color": "#9ca3af", "marginRight": 10}),
            dcc.Dropdown(id="forecast-indicator-selector",
                options=[{"label": ind["name"], "value": ind["id"]} for ind in load_indicators()],
                value="cpi", clearable=False, style={"width": 350, "display": "inline-block"}),
        ], style={"marginBottom": 20}),
        html.Div(className="chart-container", children=[
            html.Div("Prophet 分解", className="chart-title"),
            dcc.Graph(id="forecast-trend", style={"height": 200}),
            dcc.Graph(id="forecast-yearly", style={"height": 200}),
            dcc.Graph(id="forecast-weekly", style={"height": 200}),
            dcc.Graph(id="forecast-residual", style={"height": 200}),
            html.Div(id="forecast-source-footer"),
        ]),
        html.Div(className="chart-container", children=[
            html.Div("预测数值（未来 6 期）", className="chart-title"),
            html.Div(id="forecast-table"),
        ]),
    ])


def _empty_fig():
    fig = go.Figure()
    fig.update_layout(template="plotly_dark", paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e")
    return fig


def register_callbacks(app):
    @app.callback(
        [Output("forecast-trend", "figure"), Output("forecast-yearly", "figure"),
         Output("forecast-weekly", "figure"), Output("forecast-residual", "figure"),
         Output("forecast-table", "children"),
         Output("forecast-source-footer", "children")],
        Input("forecast-indicator-selector", "value"),
    )
    def update_forecast(indicator_id: str):
        """指标选择 → Prophet 分解 + 预测表 + 来源标注"""
        df = get_data(indicator_id)
        ind = get_indicator(indicator_id)
        name = ind["name"] if ind else indicator_id
        if df.empty:
            ef = _empty_fig()
            return ef, ef, ef, ef, html.Div("无数据"), make_source_footer(indicator_id)
        try:
            freq = _detect_freq(df)
            prophet_df = df.rename(columns={"date": "ds", "value": "y"})
            prophet_df["ds"] = pd.to_datetime(prophet_df["ds"])
            model = Prophet(yearly_seasonality=True, weekly_seasonality=(freq == "D"),
                daily_seasonality=False, holidays=_HOLIDAYS_DF,
                seasonality_mode="multiplicative", interval_width=0.80)
            model.add_country_holidays("CN")
            model.fit(prophet_df)
            future = model.make_future_dataframe(periods=6, freq=freq)
            fcst = model.predict(future)
            trend_fig = _build_trend_chart(fcst, name)
            yearly_fig = _build_seasonal_chart(fcst, "yearly", name)
            weekly_fig = _build_seasonal_chart(fcst, "weekly", name)
            residual_fig = _build_residual_chart(fcst, prophet_df, name)
            last_hist = df["date"].max()
            future_only = fcst[fcst["ds"] > pd.Timestamp(last_hist)]
            table = _build_forecast_table(future_only)
            return trend_fig, yearly_fig, weekly_fig, residual_fig, table, make_source_footer(indicator_id)
        except Exception:
            ef = _empty_fig()
            return ef, ef, ef, ef, html.Div("预测失败"), make_source_footer(indicator_id)


def _build_trend_chart(fcst: pd.DataFrame, name: str) -> go.Figure:
    """趋势分量图"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fcst["ds"], y=fcst["trend"], mode="lines",
        name="趋势", line=dict(color="#00d4aa", width=2)))
    fig.update_layout(title=f"{name} — 趋势", template="plotly_dark",
        paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
        font=dict(color="#9ca3af", size=11),
        xaxis=dict(gridcolor="#2d3748"), yaxis=dict(gridcolor="#2d3748"),
        margin=dict(l=40, r=20, t=40, b=20))
    return fig


def _build_seasonal_chart(fcst: pd.DataFrame, comp: str, name: str) -> go.Figure:
    """季节分量图"""
    if comp not in fcst.columns:
        fig = _empty_fig()
        fig.update_layout(title=f"{name} — {comp} (无此分量)")
        return fig
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fcst["ds"], y=fcst[comp], mode="lines",
        name=comp, line=dict(color="#f59e0b", width=2)))
    fig.update_layout(title=f"{name} — {comp} 季节性", template="plotly_dark",
        paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
        font=dict(color="#9ca3af", size=11),
        xaxis=dict(gridcolor="#2d3748"), yaxis=dict(gridcolor="#2d3748"),
        margin=dict(l=40, r=20, t=40, b=20))
    return fig


def _build_residual_chart(fcst: pd.DataFrame, actual: pd.DataFrame, name: str) -> go.Figure:
    """残差图"""
    merged = actual.merge(fcst[["ds", "yhat"]], on="ds", how="inner")
    if merged.empty:
        fig = _empty_fig()
        fig.update_layout(title=f"{name} — 残差 (无数据)")
        return fig
    merged["residual"] = merged["y"] - merged["yhat"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=merged["ds"], y=merged["residual"],
        name="残差", marker_color="#ef4444", opacity=0.7))
    fig.add_hline(y=0, line_color="#00d4aa", line_width=1)
    fig.update_layout(title=f"{name} — 残差", template="plotly_dark",
        paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
        font=dict(color="#9ca3af", size=11),
        xaxis=dict(gridcolor="#2d3748"), yaxis=dict(gridcolor="#2d3748"),
        margin=dict(l=40, r=20, t=40, b=20))
    return fig


def _build_forecast_table(future_df: pd.DataFrame) -> html.Div:
    """未来预测值表格"""
    if future_df.empty:
        return html.Div("暂无预测数据")
    rows = []
    for _, row in future_df.iterrows():
        rows.append(html.Tr([
            html.Td(str(row["ds"].date())), html.Td(f"{row['yhat']:.2f}"),
            html.Td(f"{row['yhat_lower']:.2f}"), html.Td(f"{row['yhat_upper']:.2f}"),
        ]))
    return html.Div(html.Table(className="forecast-table", children=[
        html.Thead(html.Tr([html.Th("日期"), html.Th("预测值"),
            html.Th("置信下限"), html.Th("置信上限")])),
        html.Tbody(rows),
    ]), style={"overflowX": "auto"})
