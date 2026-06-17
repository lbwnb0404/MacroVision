"""MacroVision — 宏观经济智能仪表盘入口
Phase 7: 粒子着陆页(/) + 仪表盘(/dashboard) + 侧边栏隐藏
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
    rotation="00:00", retention="30 days",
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
app = Dash(__name__, title="MacroVision",
           assets_folder=ROOT / "dashboard" / "assets",
           suppress_callback_exceptions=True)
server = app.server

# ── 注册页面回调 ──
from dashboard.pages import register_all_callbacks  # noqa: E402
register_all_callbacks(app)

# ── 布局 ──
SIDEBAR_PAGES = [
    ("/dashboard", "📊 概览", "overview"),
    ("/dashboard/detail", "📈 详情", "detail"),
    ("/dashboard/forecast", "🔮 预测", "forecast"),
    ("/dashboard/compare", "📊 对比", "compare"),
    ("/dashboard/anomaly", "⚠️ 异常", "anomaly"),
    ("/dashboard/datasource", "🗄 数据源", "datasource"),
]

LANDING_HTML = (ROOT / "landing" / "landing.html").read_text(encoding="utf-8")

from dashboard.pages import datasource, overview, detail, forecast, compare, anomaly  # noqa: E402
from data.freshness import get_freshness_summary, refresh_all  # noqa: E402

app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    dcc.Store(id="nav-store"),
    html.Div(id="app-content"),
    # postMessage 监听: iframe 发来的导航指令
    html.Script("""
window.addEventListener('message', function(e){
  if(e.data && e.data.action === 'enter') window.location.href='/dashboard';
  if(e.data && e.data.action === 'globe') window.location.href='/dashboard#globe';
});
"""),
])


@app.callback(Output("app-content", "children"), Input("url", "pathname"))
def render_app(pathname: str):
    """顶级路由: / → 着陆页 | /dashboard/* → 仪表盘"""
    if not pathname:
        pathname = "/"
    if pathname == "/":
        return html.Iframe(
            srcDoc=LANDING_HTML,
            style={"width": "100vw", "height": "100vh", "border": "none",
                   "position": "fixed", "top": 0, "left": 0, "zIndex": 9999},
        )
    if pathname.startswith("/dashboard"):
        return _dashboard_layout()
    return _page_404()


def _dashboard_layout():
    """仪表盘完整布局: 状态条 + 侧边栏 + 内容区"""
    return html.Div([
        # 全局顶部状态条
        html.Header(className="global-status-bar", children=[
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
        ]),
        # 主体区域
        html.Div(className="dashboard-container", children=[
            # 侧边栏触发区 (不可见, 感应鼠标)
            html.Div(className="sidebar-trigger"),
            # 侧边栏导航
            html.Nav(className="sidebar", children=[
                html.Div("MV", className="sidebar-logo"),
                html.Ul(className="sidebar-nav", children=[
                    html.Li(html.A(label, href=href, id=f"nav-{key}",
                                   title=label.split(maxsplit=1)[1] if " " in label else label))
                    for href, label, key in SIDEBAR_PAGES
                ]),
            ]),
            # 主内容区
            html.Main(id="page-content", className="main-content",
                      children=html.Div(className="page-header",
                                        children=[html.H1("宏观经济概览"),
                                                  html.P("核心经济指标一览")])),
        ]),
        dcc.Interval(id="global-poll", interval=60_000),
    ])


@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def route_dashboard_page(pathname: str):
    """仪表盘子路由: /dashboard/* → 对应页面"""
    page_map = {
        "/dashboard": overview.layout,
        "/dashboard/detail": detail.layout,
        "/dashboard/forecast": forecast.layout,
        "/dashboard/compare": compare.layout,
        "/dashboard/anomaly": anomaly.layout,
        "/dashboard/datasource": datasource.layout,
    }
    render = page_map.get(pathname, _page_404)
    try:
        return html.Div(children=render(), className="page-transition")
    except Exception as exc:
        logger.error(f"页面渲染失败 path={pathname}: {exc}")
        return html.Div("页面加载失败，请查看日志", className="page-header")


def _page_404():
    """404 页面"""
    return html.Div(className="page-header",
                    children=[html.H1("404 — 页面未找到"),
                              html.P("请使用侧边导航切换到有效页面")])


# ── 全局时效性状态条回调 ──

@app.callback(
    [Output("global-health-dot", "style"),
     Output("global-health-text", "children"),
     Output("global-freshness-text", "children"),
     Output("global-refresh-time", "children")],
    Input("global-poll", "n_intervals"),
)
def update_global_status(_):
    """每 60 秒轮询全局时效性汇总"""
    try:
        summary = get_freshness_summary()
    except Exception as exc:
        logger.error(f"全局状态轮询失败: {exc}")
        return {"backgroundColor": "#6b7280"}, "健康度: 未知", "新鲜率: --", "上次刷新: --"
    colors = {"good": "#00d4aa", "fair": "#f59e0b", "poor": "#ef4444"}
    labels = {"good": "良好", "fair": "一般", "poor": "较差"}
    rt = (summary.last_refresh_time or "尚未刷新").replace("T", " ")[:19]
    return ({"backgroundColor": colors.get(summary.overall_health, "#6b7280")},
            f"健康度: {labels.get(summary.overall_health, '未知')}",
            f"新鲜率: {summary.fresh_ratio}% ({summary.fresh}/{summary.total})",
            f"上次刷新: {rt}")


@app.callback(
    [Output("global-refresh-btn", "children"),
     Output("global-refresh-btn", "disabled")],
    Input("global-refresh-btn", "n_clicks"),
    prevent_initial_call=True,
)
def trigger_manual_refresh(n_clicks):
    """点击刷新按钮 → 后端并行刷新"""
    try:
        refresh_all()
        return "✅ 已刷新", False
    except Exception as exc:
        logger.error(f"手动刷新失败: {exc}")
        return "❌ 刷新失败", False


if __name__ == "__main__":
    import os
    if not os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from data.scheduler import start_scheduler
        start_scheduler(interval_minutes=30)
    logger.info("启动 Dash 开发服务器 http://127.0.0.1:8050")
    app.run(debug=True, host="127.0.0.1", port=8050)
