"""MacroVision — 宏观经济智能仪表盘入口
Phase 6: 全局时效性状态条 + 6 页路由 + dcc.Interval 轮询
"""
import sys
from pathlib import Path

from dash import Dash, Input, Output, dcc, html
from loguru import logger

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# ── 日志配置 ──
logger.remove()
logger.add(
    sink=ROOT / "logs" / "macrovision_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {module}:{line} | {message}",
    level="TRACE",
)
logger.add(
    sink=lambda msg: print(msg, end=""),
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
    level="INFO",
)
logger.info("MacroVision 启动中……")

# ── Dash 应用 ──
app = Dash(
    __name__,
    title="MacroVision",
    assets_folder=ROOT / "dashboard" / "assets",
    suppress_callback_exceptions=True,
)
server = app.server

# ── 注册页面回调 ──
from dashboard.pages import register_all_callbacks  # noqa: E402
register_all_callbacks(app)

# ── 布局 ──
SIDEBAR_PAGES = [
    ("/", "概览", "overview"),
    ("/detail", "指标详情", "detail"),
    ("/forecast", "预测中心", "forecast"),
    ("/compare", "指标对比", "compare"),
    ("/anomaly", "异常检测", "anomaly"),
    ("/datasource", "数据源", "datasource"),
]

from dashboard.pages import datasource, overview, detail, forecast, compare, anomaly  # noqa: E402
from data.freshness import get_freshness_summary, refresh_all  # noqa: E402

app.layout = html.Div(
    className="app-root",
    children=[
        # 全局顶部状态条
        html.Header(
            className="global-status-bar",
            children=[
                html.Div(id="global-health-dot", className="status-dot",
                         style={"backgroundColor": "#00d4aa"}),
                html.Span(id="global-health-text", children="健康度: 良好",
                          className="status-group"),
                html.Span(id="global-freshness-text", children="新鲜率: --",
                          className="status-group"),
                html.Span(id="global-refresh-time", children="上次刷新: --",
                          className="status-group"),
                html.Button("🔄 刷新数据", id="global-refresh-btn",
                            className="refresh-btn", n_clicks=0),
            ],
        ),
        # 主体区域（侧边栏 + 内容区）
        html.Div(
            className="dashboard-container",
            children=[
                html.Nav(
                    className="sidebar",
                    children=[
                        html.Div("MacroVision", className="sidebar-logo"),
                        html.Ul(
                            className="sidebar-nav",
                            children=[
                                html.Li(html.A(label, href=href, id=f"nav-{key}"))
                                for href, label, key in SIDEBAR_PAGES
                            ],
                        ),
                    ],
                ),
                html.Main(
                    id="page-content",
                    className="main-content",
                    children=html.Div(
                        className="page-header",
                        children=[html.H1("宏观经济概览"), html.P("核心经济指标一览")],
                    ),
                ),
            ],
        ),
        dcc.Interval(id="global-poll", interval=60_000),
        dcc.Location(id="url", refresh=False),
    ],
)


@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def route_page(pathname: str):
    """URL 路由 → 对应页面布局"""
    page_map = {
        "/": overview.layout,
        "/detail": detail.layout,
        "/forecast": forecast.layout,
        "/compare": compare.layout,
        "/anomaly": anomaly.layout,
        "/datasource": datasource.layout,
    }
    render = page_map.get(pathname, _page_404)
    try:
        content = render()
        # 给返回内容包一层淡入动画容器
        return html.Div(children=content, className="page-transition")
    except Exception as exc:
        logger.error(f"页面渲染失败 path={pathname}: {exc}")
        return html.Div("页面加载失败，请查看日志", className="page-header")


def _page_404():
    """404 页面"""
    return html.Div(
        className="page-header",
        children=[html.H1("404 — 页面未找到"), html.P("请使用侧边导航切换到有效页面")],
    )


# ── 全局时效性状态条回调 ──

@app.callback(
    [Output("global-health-dot", "style"),
     Output("global-health-text", "children"),
     Output("global-freshness-text", "children"),
     Output("global-refresh-time", "children")],
    Input("global-poll", "n_intervals"),
)
def update_global_status(_):
    """每 60 秒轮询全局时效性汇总 → 更新顶部状态条"""
    try:
        summary = get_freshness_summary()
    except Exception as exc:
        logger.error(f"全局状态轮询失败: {exc}")
        return ({"backgroundColor": "#6b7280"}, "健康度: 未知",
                "新鲜率: --", "上次刷新: --")

    # 健康度
    health_colors = {"good": "#00d4aa", "fair": "#f59e0b", "poor": "#ef4444"}
    health_labels = {"good": "良好", "fair": "一般", "poor": "较差"}
    dot_color = health_colors.get(summary.overall_health, "#6b7280")
    health_text = f"健康度: {health_labels.get(summary.overall_health, '未知')}"

    # 新鲜率
    freshness_text = f"新鲜率: {summary.fresh_ratio}% ({summary.fresh}/{summary.total})"

    # 刷新时间
    refresh_time = summary.last_refresh_time or "尚未刷新"
    if refresh_time and "T" in refresh_time:
        refresh_time = refresh_time.replace("T", " ")[:19]
    time_text = f"上次刷新: {refresh_time}"

    return {"backgroundColor": dot_color}, health_text, freshness_text, time_text


@app.callback(
    [Output("global-refresh-btn", "children"),
     Output("global-refresh-btn", "disabled")],
    Input("global-refresh-btn", "n_clicks"),
    prevent_initial_call=True,
)
def trigger_manual_refresh(n_clicks):
    """点击刷新按钮 → 调用后端并行刷新 → 按钮状态反馈"""
    try:
        refresh_all()
        logger.info("手动刷新完成")
        return "✅ 已刷新", False
    except Exception as exc:
        logger.error(f"手动刷新失败: {exc}")
        return "❌ 刷新失败", False


if __name__ == "__main__":
    # Debug 模式下避免调度器重复启动
    import os
    if not os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from data.scheduler import start_scheduler
        start_scheduler(interval_minutes=30)
    logger.info("启动 Dash 开发服务器 http://127.0.0.1:8050")
    app.run(debug=True, host="127.0.0.1", port=8050)
