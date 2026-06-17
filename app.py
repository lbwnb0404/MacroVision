"""MacroVision — 宏观经济智能仪表盘入口
Phase 1: Dash 骨架 + 5 个占位页面
"""
import sys
from pathlib import Pathimport dash
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
import yaml
from loguru import logger

# ── 项目根目录 ──
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

# ── 日志配置（loguru）──
logger.remove()
logger.add(
    sink=ROOT / "logs" / "macrovision_{YYYY-MM-DD}.log",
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

# ── 加载指标配置 ──
def load_indicators() -> list[dict]:
    """从 YAML 加载经济指标定义"""
    try:
        with open(ROOT / "config" / "indicators.yaml", encoding="utf-8") as f:
            data = yaml.safe_load(f)
        logger.info(f"已加载 {len(data['indicators'])} 个经济指标")
        return data["indicators"]
    except Exception as exc:
        logger.error(f"加载 indicators.yaml 失败: {exc}")
        return []

INDICATORS = load_indicators()

# ── Dash 应用 ──
app = Dash(
    __name__,
    title="MacroVision",
    assets_folder=ROOT / "dashboard" / "assets",
    suppress_callback_exceptions=True,
)
server = app.server  # 供 gunicorn / waitress 使用

# ── 布局 ──
SIDEBAR_PAGES = [
    ("/", "概览", "overview"),
    ("/detail", "指标详情", "detail"),
    ("/forecast", "预测中心", "forecast"),
    ("/compare", "指标对比", "compare"),
    ("/anomaly", "异常检测", "anomaly"),
]

app.layout = html.Div(
    className="dashboard-container",
    children=[
        # ── 侧边导航 ──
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
        # ── 主内容区 ──
        html.Main(
            id="page-content",
            className="main-content",
            children=html.Div(
                className="page-header",
                children=[
                    html.H1("宏观经济概览"),
                    html.P("核心经济指标一览 | 数据来源: 示例数据"),
                ],
            ),
        ),
        # ── URL 路由 ──
        dcc.Location(id="url", refresh=False),
    ],
)

# ── 页面路由回调 ──
@app.callback(Output("page-content", "children"), Input("url", "pathname"))
def route_page(pathname: str):
    """根据 URL 路径渲染对应页面"""
    page_map = {
        "/": _page_overview,
        "/detail": _page_detail,
        "/forecast": _page_forecast,
        "/compare": _page_compare,
        "/anomaly": _page_anomaly,
    }
    render = page_map.get(pathname, _page_404)
    try:
        return render()
    except Exception as exc:
        logger.error(f"页面渲染失败 path={pathname}: {exc}")
        return html.Div("页面加载失败，请查看日志", className="page-header")


def _page_overview():
    """概览页 — KPI 卡片网格 + 主趋势图"""
    return html.Div([
        html.Div(
            className="page-header",
            children=[
                html.H1("宏观经济概览"),
                html.P("核心经济指标一览 | 数据来源: 示例数据"),
            ],
        ),
        html.Div(
            id="kpi-grid",
            children=[
                html.Div(
                    className="kpi-card",
                    children=[
                        html.Div(ind["name"], className="kpi-title"),
                        html.Div("--", className="kpi-value"),
                        html.Div("加载中…", className="kpi-change"),
                    ],
                )
                for ind in INDICATORS[:6]
            ],
            style={
                "display": "grid",
                "gridTemplateColumns": "repeat(auto-fill, minmax(200px, 1fr))",
                "gap": "1rem",
                "marginBottom": "1.5rem",
            },
        ),
        html.Div(
            className="chart-container",
            children=[
                html.Div("主趋势图（选择指标后显示）", className="chart-title"),
                dcc.Graph(id="main-trend", figure={}),
            ],
        ),
    ])


def _page_detail():
    """详情页 — 单选指标 → 大图 + 统计信息"""
    return html.Div(
        className="page-header",
        children=[html.H1("指标详情"), html.P("选择指标查看详细趋势与统计信息")],
    )


def _page_forecast():
    """预测页 — Prophet 分解四图联动"""
    return html.Div(
        className="page-header",
        children=[html.H1("预测中心"), html.P("Prophet 时间序列预测与分解")],
    )


def _page_compare():
    """对比页 — 多选叠加图 + 相关性热力图"""
    return html.Div(
        className="page-header",
        children=[html.H1("指标对比"), html.P("多指标叠加对比与相关性分析")],
    )


def _page_anomaly():
    """异常页 — 异常点标注 + 健康度矩阵"""
    return html.Div(
        className="page-header",
        children=[html.H1("异常检测"), html.P("3σ / IQR 异常点识别与健康度评估")],
    )


def _page_404():
    """404 页面"""
    return html.Div(
        className="page-header",
        children=[html.H1("404 — 页面未找到"), html.P("请使用侧边导航切换到有效页面")],
    )


# ── 入口 ──
if __name__ == "__main__":
    logger.info("启动 Dash 开发服务器 http://127.0.0.1:8050")
    app.run(debug=True, host="127.0.0.1", port=8050)
