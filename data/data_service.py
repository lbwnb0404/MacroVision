"""数据服务统一接口 — Phase 5 实时优先 + TTL 缓存 + CSV 回退
数据获取优先级: AKShare > FRED > CSV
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

# ── 缓存配置（TTL = 600 秒 = 10 分钟）──
CACHE_TTL = 600

_indicator_cache: list[dict] | None = None
_data_cache: dict[str, pd.DataFrame] = {}
_cache_timestamps: dict[str, float] = {}

# ── 全局获取器实例 ──
_akshare_fetcher = AKShareFetcher()
_fred_fetcher = FREDFetcher()
_csv_fetcher = CSVFetcher(data_dir=ROOT / "data" / "csv")


def load_indicators() -> list[dict]:
    """从 YAML 加载所有经济指标定义"""
    global _indicator_cache
    if _indicator_cache is not None:
        return _indicator_cache
    try:
        path = ROOT / "config" / "indicators.yaml"
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        _indicator_cache = data["indicators"]
        logger.info(f"加载 {len(_indicator_cache)} 个指标定义")
        return _indicator_cache
    except Exception as exc:
        logger.error(f"加载指标定义失败: {exc}")
        return []


def get_indicator(indicator_id: str) -> dict | None:
    """按 ID 查找单个指标定义"""
    for ind in load_indicators():
        if ind["id"] == indicator_id:
            return ind
    return None


def _is_cache_valid(indicator_id: str) -> bool:
    """检查缓存是否在 TTL 有效期内"""
    if indicator_id not in _data_cache:
        return False
    ts = _cache_timestamps.get(indicator_id, 0)
    return (time.time() - ts) < CACHE_TTL


def get_data(indicator_id: str, force_refresh: bool = False) -> pd.DataFrame:
    """获取数据：实时优先 → CSV 回退，带 TTL 缓存

    Args:
        indicator_id: 指标 ID
        force_refresh: 强制刷新（跳过缓存）

    Returns:
        (date, value) 格式的 DataFrame
    """
    # 缓存命中且未过期
    if not force_refresh and _is_cache_valid(indicator_id):
        return _data_cache[indicator_id].copy()

    ind = get_indicator(indicator_id)
    df = pd.DataFrame()
    live_source = (ind or {}).get("live", {}).get("source", "none")

    # 1. 尝试实时数据源
    if live_source == "akshare":
        logger.info(f"实时数据: AKShare 获取 {indicator_id}")
        df = _akshare_fetcher.fetch(indicator_id)
    elif live_source == "fred":
        logger.info(f"实时数据: FRED 获取 {indicator_id}")
        df = _fred_fetcher.fetch(indicator_id)

    # 2. 实时失败 → CSV 回退
    if df.empty:
        logger.info(f"CSV 回退: {indicator_id}")
        df = _csv_fetcher.fetch(indicator_id)

    # 3. 更新缓存
    if not df.empty:
        _data_cache[indicator_id] = df.copy()
        _cache_timestamps[indicator_id] = time.time()
    return df


def get_all_data() -> dict[str, pd.DataFrame]:
    """获取所有指标的 {indicator_id: DataFrame} 映射"""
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
    global _data_cache, _cache_timestamps
    _data_cache = {}
    _cache_timestamps = {}
    logger.debug("数据缓存已清空")


def get_cache_info() -> dict:
    """返回缓存状态信息（调试用）"""
    info = {}
    for k in _data_cache:
        ts = _cache_timestamps.get(k, 0)
        age = time.time() - ts
        info[k] = {
            "rows": len(_data_cache[k]),
            "age_seconds": round(age, 1),
            "expired": age > CACHE_TTL,
        }
    return info
