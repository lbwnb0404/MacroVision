"""MacroVision — 宏观经济智能仪表盘入口
Phase 3: 5 个页面模块化，薄入口模式
"""
import sys
from pathlib import Path

from dash import Dash, dcc, html
from dash.dependencies import Input, Output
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
]

from dashboard.pages import overview, detail, forecast, compare, anomaly  # noqa: E402

app.layout = html.Div(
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
    }
    render = page_map.get(pathname, _page_404)
    try:
        return render()
    except Exception as exc:
        logger.error(f"页面渲染失败 path={pathname}: {exc}")
        return html.Div("页面加载失败，请查看日志", className="page-header")


def _page_404():
    """404 页面"""
    return html.Div(
        className="page-header",
        children=[html.H1("404 — 页面未找到"), html.P("请使用侧边导航切换到有效页面")],
    )


if __name__ == "__main__":
    # Debug 模式下避免调度器重复启动
    import os
    if not os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        from data.scheduler import start_scheduler
        start_scheduler(interval_minutes=30)
    logger.info("启动 Dash 开发服务器 http://127.0.0.1:8050")
    app.run(debug=True, host="127.0.0.1", port=8050)
