"""数据刷新调度器 — APScheduler 定时刷新数据缓存
Phase 1-4: 定时重读 CSV（为 Phase 5 实时 API 预热）
"""
from apscheduler.schedulers.background import BackgroundScheduler
from loguru import logger

from data.data_service import clear_cache, get_all_data


def refresh_data():
    """刷新全部数据缓存：清缓存 → 重新读取"""
    logger.info("调度器: 开始刷新数据缓存……")
    clear_cache()
    result = get_all_data()
    logger.info(f"调度器: 刷新完成，{len(result)} 个指标已加载")


def start_scheduler(interval_minutes: int = 30):
    """启动后台调度器，每 interval_minutes 分钟刷新一次数据

    Args:
        interval_minutes: 刷新间隔（分钟），默认 30
    """
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        refresh_data,
        trigger="interval",
        minutes=interval_minutes,
        id="data_refresh",
        name="定时数据刷新",
        next_run_time=None,  # 不立即运行，等第一次间隔
    )
    scheduler.start()
    logger.info(f"调度器已启动，每 {interval_minutes} 分钟刷新一次")
    return scheduler
