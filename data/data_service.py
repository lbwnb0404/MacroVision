"""数据服务统一接口 — 基础数据获取 + 缓存管理
Phase 6 时效性方法见 freshness.py
"""
import time
from pathlib import Path

import pandas as pd
import yaml
from loguru import logger

from data.fetchers.akshare_fetcher import AKShareFetcher
from data.fetchers.csv_fetcher import CSVFetcher
from data.fetchers.fred_fetcher import FREDFetcher

ROOT = Path(__file__).resolve().parent.parent

# ── 缓存配置 ──
CACHE_TTL = 600
_INDICATOR_CACHE: list[dict] | None = None
_DATA_CACHE: dict[str, pd.DataFrame] = {}
_CACHE_TIMESTAMPS: dict[str, float] = {}

# ── 全局获取器 ──
_AKSHARE_FETCHER = AKShareFetcher()
_FRED_FETCHER = FREDFetcher()
_CSV_FETCHER = CSVFetcher(data_dir=ROOT / "data" / "csv")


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
        logger.info(f"加载 {len(_INDICATOR_CACHE)} 个指标定义")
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
    """获取数据：实时优先 → CSV 回退，带 TTL 缓存"""
    if not force_refresh and _is_cache_valid(indicator_id):
        return _DATA_CACHE[indicator_id].copy()

    ind = get_indicator(indicator_id)
    df = pd.DataFrame()
    live_source = (ind or {}).get("live", {}).get("source", "none")

    if live_source == "akshare":
        df = _AKSHARE_FETCHER.fetch(indicator_id)
    elif live_source == "fred":
        df = _FRED_FETCHER.fetch(indicator_id)

    if df.empty:
        logger.info(f"CSV 回退: {indicator_id}")
        df = _CSV_FETCHER.fetch(indicator_id)

    if not df.empty:
        _DATA_CACHE[indicator_id] = df.copy()
        _CACHE_TIMESTAMPS[indicator_id] = time.time()
    return df


def get_all_data() -> dict[str, pd.DataFrame]:
    """获取所有指标数据"""
    indicators = load_indicators()
    result = {}
    for ind in indicators:
        df = get_data(ind["id"])
        if not df.empty:
            result[ind["id"]] = df
    logger.info(f"获取全部数据: {len(result)}/{len(indicators)} 指标成功")
    return result


def clear_cache():
    """清空全部数据缓存"""
    global _DATA_CACHE, _CACHE_TIMESTAMPS
    _DATA_CACHE = {}
    _CACHE_TIMESTAMPS = {}
    logger.debug("数据缓存已清空")


def get_cache_info() -> dict:
    """返回缓存状态信息"""
    info = {}
    for k in _DATA_CACHE:
        ts = _CACHE_TIMESTAMPS.get(k, 0)
        age = time.time() - ts
        info[k] = {
            "rows": len(_DATA_CACHE[k]),
            "age_seconds": round(age, 1),
            "expired": age > CACHE_TTL,
        }
    return info


# ── 内部方法（供本模块和 freshness.py 使用）──

def _is_cache_valid(indicator_id: str) -> bool:
    """检查缓存是否在 TTL 有效期内"""
    if indicator_id not in _DATA_CACHE:
        return False
    ts = _CACHE_TIMESTAMPS.get(indicator_id, 0)
    return (time.time() - ts) < CACHE_TTL
