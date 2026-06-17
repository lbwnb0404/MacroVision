"""政策事件数据加载器 — 加载/过滤政策事件
数据来源: data/events/policy_events.csv
"""
from pathlib import Path

import pandas as pd
from loguru import logger

EVENTS_DIR = Path(__file__).resolve().parent
CSV_PATH = EVENTS_DIR / "policy_events.csv"

_events_cache: pd.DataFrame | None = None


def load_events(refresh: bool = False) -> pd.DataFrame:
    """加载全部政策事件

    Returns:
        DataFrame 列: date, event_type, title, description, importance
    """
    global _events_cache
    if _events_cache is not None and not refresh:
        return _events_cache.copy()

    if not CSV_PATH.exists():
        logger.warning(f"事件文件不存在: {CSV_PATH}")
        return pd.DataFrame(columns=["date", "event_type", "title", "description", "importance"])

    try:
        df = pd.read_csv(CSV_PATH, encoding="utf-8")
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date", ascending=False).reset_index(drop=True)
        _events_cache = df
        logger.info(f"加载 {len(df)} 条政策事件")
        return df.copy()
    except Exception as exc:
        logger.error(f"加载政策事件失败: {exc}")
        return pd.DataFrame(columns=["date", "event_type", "title", "description", "importance"])


def get_events_for_range(start: str, end: str) -> pd.DataFrame:
    """按时间范围过滤事件

    Args:
        start: 起始日期 "YYYY-MM-DD"
        end: 结束日期 "YYYY-MM-DD"

    Returns:
        时间范围内的所有事件
    """
    df = load_events()
    if df.empty:
        return df
    mask = (df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))
    return df[mask].copy()


def get_event_types() -> list[str]:
    """获取所有事件类型列表"""
    df = load_events()
    if df.empty:
        return []
    return sorted(df["event_type"].unique().tolist())
