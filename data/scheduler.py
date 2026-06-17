"""数据刷新调度器 — Phase 6: 主动触发模式
APScheduler 只负责调用 refresh_all() 更新数据层缓存，
不直接操作前端。前端通过 freshness.py 查询状态。
"""
from apscheduler.schedulers.background import BackgroundScheduler
from loguru import logger

from data.freshness import refresh_all


def trigger_refresh():
    """执行一次完整刷新（供调度器或 CLI 调用）"""
    logger.info("调度器: 开始主动刷新数据缓存……")
    summary = refresh_all()
    logger.info(f"调度器: 刷新完成 — 新鲜率 {summary.fresh_ratio}% ({summary.fresh}/{summary.total})")
    return summary


def start_scheduler(interval_minutes: int = 30):
    """启动后台调度器，每 interval_minutes 分钟执行一次 trigger_refresh

    Args:
        interval_minutes: 刷新间隔（分钟），默认 30
    """
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        trigger_refresh,
        trigger="interval",
        minutes=interval_minutes,
        id="data_refresh",
        name="定时数据层刷新",
        next_run_time=None,
    )
    scheduler.start()
    logger.info(f"调度器已启动，每 {interval_minutes} 分钟主动刷新一次")
    return scheduler
