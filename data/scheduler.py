"""数据刷新调度器 — Phase 9: 后台缓存刷新
启动时不拉取数据（直接读 SQLite 缓存瞬间显示）
后台每 30 分钟调用 refresh_cache() 更新
"""
from apscheduler.schedulers.background import BackgroundScheduler
from loguru import logger

from data.data_service import refresh_cache


def trigger_refresh():
    """执行一次后台缓存刷新"""
    logger.info("调度器: 后台缓存刷新开始……")
    refresh_cache()
    from data.storage.cache_db import all_cache_ages
    ages = all_cache_ages()
    if ages:
        avg = sum(ages.values()) / len(ages)
        logger.info(f"调度器: 刷新完成，{len(ages)} 个指标缓存，平均距今 {avg:.0f} 秒")


def start_scheduler(interval_minutes: int = 30):
    """启动后台调度器"""
    scheduler = BackgroundScheduler()
    scheduler.add_job(trigger_refresh, trigger="interval",
                      minutes=interval_minutes, id="data_refresh",
                      name="后台缓存刷新", next_run_time=None)
    scheduler.start()
    logger.info(f"调度器已启动，每 {interval_minutes} 分钟后台刷新一次")
    return scheduler
