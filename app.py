"""MacroVision — 宏观经济智能仪表盘入口
"""
import sys
from pathlib import Path

from dash import Dash, Input, Output, dcc, html
from loguru import logger

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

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

app = Dash(__name__, title="MacroVision",
           assets_folder=ROOT / "dashboard" / "assets",
           routes_pathname_prefix="/dashboard/",
           suppress_callback_exceptions=True)
server = app.server

@server.route("/favicon.ico")
def favicon():
    return "", 204

@server.route("/")
def serve_landing():
    return (ROOT / "landing" / "landing.html").read_text("utf-8")

@server.route("/js/<path:filename>")
def serve_threejs(filename):
    filepath = ROOT / "landing" / "js" / filename
    if filepath.exists():
        return filepath.read_bytes(), 200, {"Content-Type": "application/javascript"}
    return "Not found", 404

# ── 注册页面回调 ──
from dashboard.pages import register_all_callbacks  # noqa: E402
register_all_callbacks(app)

# ── 布局 ──
SIDEBAR_PAGES = [
    ("/dashboard/", "📊 概览", "overview"),
    ("/dashboard/detail", "📈 详情", "detail"),
    ("/dashboard/forecast", "🔮 预测", "forecast"),
    ("/dashboard/compare", "📊 对比", "compare"),
    ("/dashboard/anomaly", "⚠️ 异常", "anomaly"),
    ("/dashboard/econometric", "🔬 计量", "econometric"),
    ("/dashboard/techstack", "⚙ 技术", "techstack"),
    ("/dashboard/datasource", "🗄 数据源", "datasource"),
]

from dashboard.pages import datasource, econometric, techstack, overview, detail, forecast, compare, anomaly  # noqa: E402
from data.freshness import get_freshness_summary, refresh_all

app.layout = html.Div([
    dcc.Location(id="url", refresh=False),
    html.Div(id="app-content"),
])

@app.callback(Output("app-content", "children"), Input("url", "pathname"))
def render_dashboard(pathname: str):
    """仪表盘路由: /dashboard/* → 对应页面"""
    if not pathname or pathname == "/":
        # Dash 只处理 /dashboard/
        return html.Div("请打开 <a href='/'>着陆页</a>")
    return _dashboard_layout()

def _dashboard_layout():
    """仪表盘布局: 状态条+侧边栏+内容区"""
    return html.Div([
        html.Header(className="global-status-bar", children=[
            html.Div(id="global-health-dot", className="status-dot",
                     style={"backgroundColor": "#00d4aa"}),
            html.Span(id="global-health-text", children="健康度: 良好",
                      className="status-group"),
            html.Span(id="global-freshness-text", children="新鲜率: --",
                      className="status-group"),
            html.Span(id="global-refresh-time", children="上次刷新: --",
                      className="status-group"),
            html.Div(id="global-alert-area", className="alert-area",
                     children=[]),
            html.Button("🔄 刷新数据", id="global-refresh-btn",
                        className="refresh-btn", n_clicks=0),
        ]),
        html.Div(className="dashboard-container", children=[
            html.Div(className="sidebar-trigger"),
            html.Nav(className="sidebar", children=[
                html.Div("MV", className="sidebar-logo"), html.Ul(className="sidebar-nav", children=[
                    html.Li(html.A(label, href=href, id=f"nav-{key}",
                                   title=label.split(maxsplit=1)[1] if " " in label else label))
                    for href, label, key in SIDEBAR_PAGES
                ]),
            ]),
            html.Main(id="page-content", className="main-content",
                      children=html.Div(className="page-header",
                                        children=[html.H1("宏观经济概览"),
                                                  html.P("核心经济指标一览")])),
        ]),
        dcc.Interval(id="global-poll", interval=60_000),
        dcc.Interval(id="alert-poll", interval=30_000),
    ])

@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def route_dashboard_page(pathname: str):
    """仪表盘子路由: /dashboard/* → 对应页面"""
    page_map = {
        "/dashboard/": overview.layout,
        "/dashboard/detail": detail.layout,
        "/dashboard/forecast": forecast.layout,
        "/dashboard/compare": compare.layout,
        "/dashboard/anomaly": anomaly.layout,
        "/dashboard/econometric": econometric.layout,
        "/dashboard/techstack": techstack.layout,
        "/dashboard/datasource": datasource.layout,
    }
    render = page_map.get(pathname, _page_404)
    try:
        return html.Div(children=render(), className="page-transition")
    except Exception as exc:
        logger.error(f"页面渲染失败 path={pathname}: {exc}")
        return html.Div("页面加载失败，请查看日志", className="page-header")

def _page_404():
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
    try:
        summary = get_freshness_summary()
    except Exception:
        h = {"backgroundColor": "#6b7280"}
        return h, "健康度: 未知", "新鲜率: --", "上次刷新: --"
    colors = {"good": "#00d4aa", "fair": "#f59e0b", "poor": "#ef4444"}
    labels = {"good": "良好", "fair": "一般", "poor": "较差"}
    rt = (summary.last_refresh_time or "尚未刷新").replace("T", " ")[:19]
    return ({"backgroundColor": colors.get(summary.overall_health, "#6b7280")},
            f"健康度: {labels.get(summary.overall_health, '未知')}",
            f"新鲜率: {summary.fresh_ratio}% ({summary.fresh}/{summary.total})",
            f"上次刷新: {rt}")

@app.callback(
    Output("global-alert-area", "children"),
    Input("alert-poll", "n_intervals"),
)
def update_alerts(_):

    try:
        from data.thresholds import get_active_alerts
        alerts = get_active_alerts()
        if not alerts:
            return []
        badges = []
        for a in alerts[:3]:
            color = "#ef4444" if a.get("level") == "danger" else "#f59e0b"
            badges.append(html.Span(a.get("message", ""),
                          style={"backgroundColor": color, "color": "white",
                                 "padding": "2px 8px", "borderRadius": 4,
                                 "fontSize": 12, "marginLeft": 6}))
        return badges
    except Exception:
        return []

@app.callback(
    [Output("global-refresh-btn", "children"),
     Output("global-refresh-btn", "disabled")],
    Input("global-refresh-btn", "n_clicks"),
    prevent_initial_call=True,
)
def trigger_manual_refresh(n_clicks):
    try:
        refresh_all()
        return "✅ 已刷新", False
    except Exception:
        return "❌ 刷新失败", False

if __name__ == "__main__":
    import os
    if not os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from data.scheduler import start_scheduler
        start_scheduler(interval_minutes=30)
    logger.info("启动 Dash 开发服务器 http://127.0.0.1:8050")
    app.run(debug=True, host="127.0.0.1", port=8050)
