"""数据刷新调度器 — Phase 9: 后台缓存刷新 + 每日自动维护
启动时不拉取数据（直接读 SQLite 缓存瞬间显示）
后台每 30 分钟调用 refresh_cache() 更新
每天 10:00 执行自动维护（LPR检测+新鲜度报告+缓存清理）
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
    """启动后台调度器（缓存刷新 + 每日自动维护）"""
    from data import auto_maintenance
    scheduler = BackgroundScheduler()
    scheduler.add_job(trigger_refresh, trigger="interval",
                      minutes=interval_minutes, id="data_refresh",
                      name="后台缓存刷新", next_run_time=None)
    scheduler.add_job(auto_maintenance.run_all, trigger="cron",
                      hour=10, id="daily_maintenance", name="每日自动维护")
    scheduler.start()
    logger.info(f"调度器已启动: 每 {interval_minutes} 分钟刷新缓存 + 每天 10:00 自动维护")
    return scheduler
