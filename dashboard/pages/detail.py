"""指标详情页 — 单选指标 → 大图 + 预测线 + 置信区间 + 统计信息 + PDF 导出"""
import io
import dash
import pandas as pd
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

from analytics.descriptors import basic_stats, mom_change, yoy_change
from analytics.forecasters import forecast as prophet_forecast
from dashboard.components.event_annotations import add_event_lines
from dashboard.components.source_footer import make_source_footer
from dashboard.reports import generate_report
from data.data_service import get_data, get_indicator, load_indicators

def layout():
    """详情页布局"""
    return html.Div([
        html.Div(
            className="page-header",
            children=[
                html.H1("指标详情"),
                html.P("选择指标查看详细趋势、预测与统计信息"),
            ],
        ),
        html.Div([
            html.Span("选择指标: ", style={"color": "#9ca3af", "marginRight": 10}),
            dcc.Dropdown(
                id="detail-indicator-selector",
                options=[{"label": ind["name"], "value": ind["id"]} for ind in load_indicators()],
                value="cpi",
                clearable=False,
                style={"width": 350, "display": "inline-block"},
            ),
            html.Button("导出 PDF", id="detail-export-btn",
                style={"marginLeft": 15, "padding": "6px 16px",
                       "backgroundColor": "#00d4aa", "color": "#0b0f19",
                       "border": "none", "borderRadius": 4, "cursor": "pointer",
                       "fontWeight": 600, "display": "inline-block", "verticalAlign": "middle"}),
            dcc.Download(id="detail-download"),
        ], style={"marginBottom": 20}),
        html.Div([
            html.Span("日期范围: ", style={"color": "#9ca3af", "marginRight": 10}),
            dcc.DatePickerRange(
                id="detail-date-range",
                start_date_placeholder_text="开始日期",
                end_date_placeholder_text="结束日期",
                display_format="YYYY-MM-DD",
                month_format="YYYY年M月",
                style={"display": "inline-block"},
            ),
        ], style={"marginBottom": 15}),
        html.Div(
            className="chart-container",
            children=[
                html.Div(id="detail-data-warning"),
                dcc.Graph(id="detail-main-chart", style={"height": 450}),
                html.Div(id="detail-source-footer"),
            ],
        ),
        html.Div(
            className="chart-container",
            children=[
                html.Div("统计信息", className="chart-title"),
                html.Div(id="detail-stats", className="stats-grid"),
            ],
        ),
        html.Div(id="detail-insight", className="insight-box"),
    ])

def register_callbacks(app):
    """注册详情页回调"""

    @app.callback(
        [Output("detail-main-chart", "figure"),
         Output("detail-stats", "children"),
         Output("detail-source-footer", "children"),
         Output("detail-data-warning", "children")],
        [Input("detail-indicator-selector", "value"),
         Input("detail-date-range", "start_date"),
         Input("detail-date-range", "end_date")],
    )
    def update_detail(indicator_id: str, start_date: str, end_date: str):

        df = get_data(indicator_id)
        ind = get_indicator(indicator_id)
        name = ind["name"] if ind else indicator_id
        unit = ind.get("unit", "")
        if start_date:
            df = df[df["date"] >= pd.Timestamp(start_date)]
        if end_date:
            df = df[df["date"] <= pd.Timestamp(end_date)]

        # LPR 利率用阶梯图，其他用平滑折线
        line_shape = "hv" if indicator_id in ("lpr_1y", "lpr_5y") else "linear"

        # 数据稀疏警告（< 50 条样本）
        sparse_warning = html.Div("⚠️ 数据样本有限",className="data-warning") if 0<len(df)<50 else ""

        if df.empty:
            return go.Figure(), html.Div("无数据"), make_source_footer(indicator_id), ""

        # 预测
        forecast_result = prophet_forecast(df, periods=6)

        # 绘图
        fig = go.Figure()
        # 历史数据
        fig.add_trace(go.Scatter(
            x=df["date"], y=df["value"],
            mode="lines+markers",
            name="历史",
            line=dict(color="#00d4aa", width=2, shape=line_shape),
            marker=dict(size=4),
        ))
        if not forecast_result.empty:
            last_hist = df["date"].max()
            future = forecast_result[forecast_result["date"] > last_hist]
            if not future.empty:
                # 置信区间
                fig.add_trace(go.Scatter(
                    x=list(future["date"]) + list(future["date"][::-1]),
                    y=list(future["置信上限"]) + list(future["置信下限"][::-1]),
                    fill="toself",
                    fillcolor="rgba(0, 212, 170, 0.15)",
                    line=dict(width=0),
                    name="80% 置信区间",
                    showlegend=True,
                ))
                # 预测线
                fig.add_trace(go.Scatter(
                    x=future["date"], y=future["预测值"],
                    mode="lines+markers",
                    name="预测",
                    line=dict(color="#f59e0b", width=2, dash="dash"),
                    marker=dict(size=4, color="#f59e0b"),
                ))

        fig.update_layout(
            title=f"{name} — 历史与预测",
            template="plotly_dark",
            paper_bgcolor="#1a1f2e",
            plot_bgcolor="#1a1f2e",
            font=dict(color="#e5e7eb"),
            xaxis=dict(title="日期", gridcolor="#2d3748", tickformat="%Y年%m月"),
            yaxis=dict(title=unit, gridcolor="#2d3748"),
            margin=dict(l=40, r=20, t=40, b=40),
            hovermode="x unified",
            legend=dict(orientation="h", y=1.1),
        )

        # 叠加政策事件标注
        fig = add_event_lines(fig, df)

        stats = basic_stats(df)
        mom = mom_change(df)
        yoy = yoy_change(df)

        stats_cards = [
            _stat_card("均值", f"{stats.get('均值', '--')}"),
            _stat_card("中位数", f"{stats.get('中位数', '--')}"),
            _stat_card("标准差", f"{stats.get('标准差', '--')}"),
            _stat_card("最新值", f"{stats.get('最新值', '--')}"),
            _stat_card("最新环比", f"{mom['环比(%)'].iloc[-1]:+.2f}%" if not mom.empty else "--"),
            _stat_card("最新同比", f"{yoy['同比(%)'].iloc[-1]:+.2f}%" if not yoy.empty else "--"),
            _stat_card("样本量", f"{stats.get('样本量', 0)}"),
        ]

        return fig, stats_cards, make_source_footer(indicator_id), sparse_warning

    @app.callback(Output("detail-insight","children"),Input("detail-indicator-selector","value"))
    def update_insight(indicator_id):
        I={}
        I["cpi"]="居民消费价格指数（CPI）衡量一篮子消费品和服务的价格变动，是衡量通货膨胀的核心指标。"
        I["ppi"]="工业生产者出厂价格指数（PPI）反映工业企业产品出厂价格变动。PPI 受大宗商品价格和国际市场影响较大。"
        I["pmi"]="制造业采购经理指数（PMI）是经济运行的先行指标，50 为荣枯分水岭。PMI 高于 50 表示制造业扩张。"
        I["gdp"]="国内生产总值（GDP）是衡量经济规模的综合性指标，由国家统计局每季度发布。"
        I["m2"]="广义货币供应量（M2）反映全社会的货币供给总量。M2 同比增速在 8-12% 之间被认为是合理区间。"
        I["lpr_1y"]="贷款市场报价利率（1 年期 LPR）是商业银行对其最优质客户执行的贷款利率，由央行每月 20 日报价。"
        I["lpr_5y"]="贷款市场报价利率（5 年期 LPR）是房贷利率的基准，是房地产调控的重要工具。"
        I["retail_sales"]="社会消费品零售总额反映居民消费需求的活跃程度。消费已成为中国经济增长的第一驱动力。"
        I["fai"]="固定资产投资反映基础设施、制造业和房地产三大领域的投资规模。"
        I["trade"]="进出口贸易差额反映一国对外贸易的总体规模。贸易顺差拉动 GDP 增长。"
        I["iav"]="工业增加值反映工业企业生产的运行状况，是观察短期经济走势的高频指标。"
        I["unemployment"]="城镇调查失业率反映城镇劳动力的就业状况。失业率与 GDP 增速呈负相关。"
        I["usdcny"]="美元兑人民币汇率反映人民币的相对价值。汇率受中美利差、资本流动和央行政策共同影响。"
        I["real_estate"]="房地产行业关联上下游 50 多个行业，是中国经济的重要支柱。"
        I["auto_sales"]="汽车产业是仅次于房地产的第二大消费品市场。"
        I["electricity"]="发电量是衡量经济活动的高频实物指标，与 GDP 增速高度相关。"
        text = I.get(indicator_id, "")
        if not text:
            return html.Div()
        return html.Div([
            html.Div("解读", className="insight-title"),
            html.Div(text, className="insight-text"),
        ])

def _stat_card(label: str, value: str):
    return html.Div(className="stat-card", children=[
        html.Div(label, className="stat-label"),
        html.Div(value, className="stat-value"),
    ])