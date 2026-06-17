"""数据服务统一接口 — 供 Dashboard 页面调用
封装指标定义加载 + CSVFetcher 数据获取
"""
from pathlib import Path

import pandas as pd
import yaml
from loguru import logger

from data.fetchers.csv_fetcher import CSVFetcher

ROOT = Path(__file__).resolve().parent.parent

# ── 全局缓存 ──
_indicator_cache: list[dict] | None = None
_data_cache: dict[str, pd.DataFrame] = {}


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


def get_data(indicator_id: str, force_refresh: bool = False) -> pd.DataFrame:
    """获取指定指标的 (date, value) DataFrame，带缓存"""
    if not force_refresh and indicator_id in _data_cache:
        return _data_cache[indicator_id].copy()
    fetcher = CSVFetcher(data_dir=ROOT / "data" / "csv")
    df = fetcher.fetch(indicator_id)
    if not df.empty:
        _data_cache[indicator_id] = df.copy()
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
    """清空数据缓存（强制下次重新读取）"""
    global _data_cache
    _data_cache = {}
    logger.debug("数据缓存已清空")
