"""数据服务统一接口 — Phase 9: SQLite 持久化缓存 + 后台刷新
数据获取优先级: SQLite缓存 > 内存缓存 > AKShare > CSV
"""
import time
from pathlib import Path

import pandas as pd
import yaml
from loguru import logger

from data.fetchers.akshare_fetcher import AKShareFetcher
from data.fetchers.csv_fetcher import CSVFetcher
from data.fetchers.fred_fetcher import FREDFetcher
from data.storage.cache_db import (
    cache_age,
    delete_data_cache,
    init_db,
    read_data_cache,
    write_data_cache,
)

ROOT = Path(__file__).resolve().parent.parent

# ── 缓存配置 ──
CACHE_TTL = 600
_INDICATOR_CACHE: list[dict] | None = None
_MEM_CACHE: dict[str, pd.DataFrame] = {}
_MEM_TIMESTAMPS: dict[str, float] = {}

# ── 获取器 ──
_AKSHARE = AKShareFetcher()
_FRED = FREDFetcher()
_CSV = CSVFetcher(data_dir=ROOT / "data" / "csv")

# 初始化 SQLite 缓存表
init_db()


def load_indicators() -> list[dict]:
    """从 YAML 加载所有经济指标定义"""
    global _INDICATOR_CACHE
    if _INDICATOR_CACHE is not None:
        return _INDICATOR_CACHE
    try:
        path = ROOT / "config" / "indicators.yaml"
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        _INDICATOR_CACHE = data["indicators"]
        return _INDICATOR_CACHE
    except Exception as exc:
        logger.error(f"加载指标定义失败: {exc}")
        return []


def get_indicator(indicator_id: str) -> dict | None:
    """按 ID 查找单个指标定义"""
    for ind in load_indicators():
        if ind["id"] == indicator_id:
            return ind
    return None


def get_data(indicator_id: str, force_refresh: bool = False) -> pd.DataFrame:
    """获取数据：SQLite缓存 > 内存缓存 > AKShare > CSV，结果写入 SQLite"""
    # 1. SQLite 缓存（持久化）
    if not force_refresh:
        db_df = read_data_cache(indicator_id)
        if db_df is not None:
            db_df.attrs["indicator_id"] = indicator_id
            _MEM_CACHE[indicator_id] = db_df.copy()
            _MEM_TIMESTAMPS[indicator_id] = time.time()
            return db_df

    # 2. 内存缓存
    if not force_refresh and _mem_cache_valid(indicator_id):
        return _MEM_CACHE[indicator_id].copy()

    # 3. 实时获取
    ind = get_indicator(indicator_id)
    df = pd.DataFrame()
    live_source = (ind or {}).get("live", {}).get("source", "none")

    if live_source == "akshare":
        df = _AKSHARE.fetch(indicator_id)
    elif live_source == "fred":
        df = _FRED.fetch(indicator_id)
    if df.empty:
        df = _CSV.fetch(indicator_id)

    # 4. 更新双缓存
    if not df.empty:
        df.attrs["indicator_id"] = indicator_id
        _MEM_CACHE[indicator_id] = df.copy()
        _MEM_TIMESTAMPS[indicator_id] = time.time()
        write_data_cache(indicator_id, df)
    return df


def get_all_data() -> dict[str, pd.DataFrame]:
    """获取所有指标数据"""
    indicators = load_indicators()
    result = {}
    for ind in indicators:
        df = get_data(ind["id"])
        if not df.empty:
            result[ind["id"]] = df
    return result


def refresh_cache(indicator_ids: list[str] | None = None):
    """后台刷新缓存：拉取最新数据并更新 SQLite

    Args:
        indicator_ids: 指定指标列表，None 表示刷新全部
    """
    indicators = load_indicators()
    targets = [ind for ind in indicators
               if indicator_ids is None or ind["id"] in indicator_ids]
    for ind in targets:
        iid = ind["id"]
        try:
            df = pd.DataFrame()
            src = ind.get("live", {}).get("source", "none")
            if src == "akshare":
                df = _AKSHARE.fetch(iid)
            if df.empty:
                df = _CSV.fetch(iid)
            if not df.empty:
                _MEM_CACHE[iid] = df.copy()
                _MEM_TIMESTAMPS[iid] = time.time()
                write_data_cache(iid, df)
                logger.debug(f"缓存刷新: {iid} ({len(df)} 行)")
        except Exception as exc:
            logger.warning(f"缓存刷新失败 {iid}: {exc}")


def get_cache_info() -> dict:
    """返回缓存状态"""
    ages = {k: round(time.time() - v, 1) for k, v in _MEM_TIMESTAMPS.items()}
    return {k: {"rows": len(_MEM_CACHE[k]), "age_seconds": ages.get(k, -1),
                "expired": ages.get(k, 999) > CACHE_TTL} for k in _MEM_CACHE}


def clear_cache():
    """清空全部缓存（内存 + SQLite）"""
    _MEM_CACHE.clear()
    _MEM_TIMESTAMPS.clear()
    for ind in load_indicators():
        delete_data_cache(ind["id"])


def _mem_cache_valid(indicator_id: str) -> bool:
    """检查内存缓存是否有效"""
    ts = _MEM_TIMESTAMPS.get(indicator_id)
    return ts is not None and (time.time() - ts) < CACHE_TTL
