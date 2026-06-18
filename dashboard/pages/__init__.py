"""Dashboard 页面模块 — 统一注册入口"""
from dashboard.pages import anomaly, compare, datasource, detail, econometric, forecast, overview, techstack


def register_all_callbacks(app):
    """注册所有页面的回调函数"""
    overview.register_callbacks(app)
    detail.register_callbacks(app)
    forecast.register_callbacks(app)
    compare.register_callbacks(app)
    anomaly.register_callbacks(app)
    econometric.register_callbacks(app)
    datasource.register_callbacks(app)
    techstack.register_callbacks(app)
