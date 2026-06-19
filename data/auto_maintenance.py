"""数据自动维护工具 — LPR检测 + 利率检测 + 新鲜度报告 + 缓存清理

用法:
    python -m data.auto_maintenance              # 一键全部执行
    python -m data.auto_maintenance --report-only  # 只看报告不修改
"""
import argparse
import csv
import sys
from datetime import datetime, timedelta
from pathlib import Path

from loguru import logger

EVENTS_CSV = Path(__file__).resolve().parent / "events" / "policy_events.csv"


# ── 工具函数 ──

def _read_existing_dates() -> set:
    """读取 CSV 中已有事件的日期集合"""
    if not EVENTS_CSV.exists():
        return set()
    with open(EVENTS_CSV, encoding="utf-8") as f:
        return {row["date"] for row in csv.DictReader(f)}


def _append_event(date: str, event_type: str, title: str, desc: str, importance: str = "高"):
    """追加一行事件到 CSV"""
    exists = _read_existing_dates()
    if date in exists:
        return False
    with open(EVENTS_CSV, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if f.tell() == 0:
            w.writerow(["date", "event_type", "title", "description", "importance"])
        w.writerow([date, event_type, title, desc, importance])
    logger.info(f"新增事件 [{event_type}] {title}")
    return True


# ── 检测函数 ──

def check_lpr() -> int:
    """检测 LPR 变动并写入事件"""
    try:
        import akshare as ak
        import pandas as pd
        df = ak.macro_china_lpr()
        if df.empty:
            logger.warning("LPR 数据为空")
            return 0
        # 只检测 2019-08 (LPR改革) 之后的数据
        df = df[pd.to_datetime(df["TRADE_DATE"]) >= "2019-08-01"]
        added = 0
        for col, label in [("LPR1Y", "1年期LPR"), ("LPR5Y", "5年期LPR")]:
            vals = df[["TRADE_DATE", col]].dropna().values
            prev_val = None
            for date, val in vals:
                d = str(pd.Timestamp(date).date())[:10]
                if prev_val is not None and abs(val - prev_val) > 0.01:
                    bp = int(abs(val - prev_val) * 100)
                    direction = "上调" if val > prev_val else "下调"
                    title = f"{label}{direction}{bp}基点至{val:.2f}%"
                    desc = f"{label}从{prev_val:.2f}%调整为{val:.2f}%"
                    if _append_event(d, "lpr_adjust", title, desc):
                        added += 1
                prev_val = val
        logger.info(f"LPR 检测完成，新增 {added} 条事件")
        return added
    except Exception as exc:
        logger.warning(f"LPR 检测失败: {exc}")
        return 0


def check_rates() -> int:
    """检测银行利率变动并写入事件"""
    try:
        import akshare as ak
        import pandas as pd
        df = ak.macro_bank_china_interest_rate()
        if df.empty:
            return 0
        added = 0
        vals = df[["日期", "数值"]].dropna().values if "日期" in df.columns else df.values
        prev_val = None
        for row in vals:
            d = str(row[0])[:10]
            val = float(row[1])
            if prev_val is not None and abs(val - prev_val) > 0.01:
                direction = "上调" if val > prev_val else "下调"
                title = f"央行利率{direction}至{val:.2f}%"
                desc = f"央行基准利率从{prev_val:.2f}%调整为{val:.2f}%"
                if _append_event(d, "rate_adjust", title, desc):
                    added += 1
            prev_val = val
        logger.info(f"利率检测完成，新增 {added} 条事件")
        return added
    except Exception as exc:
        logger.warning(f"利率检测跳过: {exc}")
        return 0


def report_freshness():
    """输出数据新鲜度报告到日志"""
    try:
        from data.freshness import get_freshness_summary, get_source_info
        summary = get_freshness_summary()
        logger.info("=" * 40)
        logger.info("  数据新鲜度报告")
        logger.info(f"  新鲜: {summary.fresh}  |  过时: {summary.stale}  |  CSV回退: {summary.csv_fallback}")
        logger.info("-" * 40)
        for info in summary.indicators:
            if info.status == "fresh":
                logger.info(f"  {info.indicator_id:15s} — 新鲜 (最新: {info.latest_date})")
            elif info.status == "csv_fallback":
                logger.info(f"  {info.indicator_id:15s} — CSV回退")
            else:
                detail = get_source_info(info.indicator_id)
                days = detail.days_since_update
                logger.info(f"  {info.indicator_id:15s} — 过时 (最新: {info.latest_date}, 已过 {days} 天)")
        logger.info("=" * 40)
    except Exception as exc:
        logger.warning(f"新鲜度报告失败: {exc}")


def clean_cache(days: int = 30) -> int:
    """清理 30 天前的预测缓存"""
    try:
        import sqlite3
        from data.storage.cache_db import DB_PATH
        conn = sqlite3.connect(str(DB_PATH))
        cutoff = (datetime.now() - timedelta(days=days)).isoformat()
        cursor = conn.execute("DELETE FROM forecast_cache WHERE updated_at < ?", (cutoff,))
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        if deleted:
            logger.info(f"清理 {deleted} 条过期预测缓存（> {days} 天）")
        else:
            logger.debug("无过期预测缓存")
        return deleted
    except Exception as exc:
        logger.warning(f"缓存清理失败: {exc}")
        return 0


def run_all():
    """一键全部执行"""
    logger.info("→ 自动维护开始")
    results = {}
    for name, fn in [("LPR检测", check_lpr), ("利率检测", check_rates),
                     ("缓存清理", clean_cache), ("新鲜度报告", report_freshness)]:
        try:
            r = fn()
            results[name] = r
        except Exception as exc:
            logger.error(f"{name} 异常: {exc}")
            results[name] = None
    logger.info(f"→ 自动维护完成: {results}")


def main():
    parser = argparse.ArgumentParser(description="MacroVision 自动维护工具")
    parser.add_argument("--report-only", action="store_true", help="只运行报告和缓存清理")
    args = parser.parse_args()

    if args.report_only:
        clean_cache()
        report_freshness()
    else:
        run_all()


if __name__ == "__main__":
    # 移除默认 logger 避免格式混乱
    logger.remove()
    logger.add(lambda msg: print(msg, end=""),
               format="{time:HH:mm:ss} | {level:7s} | {message}", level="INFO")
    main()
