"""数据时效性管理 — Phase 6: 单指标时效性 + 全局汇总 + 并行刷新
依赖 data_service 的缓存与获取器
"""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

import pandas as pd
from loguru import logger

from data.data_service import (
    _AKSHARE_FETCHER,
    _CACHE_TIMESTAMPS,
    _CSV_FETCHER,
    _DATA_CACHE,
    _is_cache_valid,
    get_indicator,
    load_indicators,
)
from data.models import FreshnessSummary, SourceInfo

_LAST_REFRESH_TIME: str | None = None


def get_source_info(indicator_id: str) -> SourceInfo:
    """获取单个指标的时效性信息"""
    ind = get_indicator(indicator_id)
    if not ind:
        return SourceInfo(indicator_id=indicator_id, name="未知", source_label="", frequency="", expected_day=0)

    df = _DATA_CACHE.get(indicator_id, pd.DataFrame())
    ts = _CACHE_TIMESTAMPS.get(indicator_id)
    # 缓存为空时自动获取
    if df.empty:
        from data.data_service import get_data
        df = get_data(indicator_id)
        ts = _CACHE_TIMESTAMPS.get(indicator_id)
    cached_at = datetime.fromtimestamp(ts).isoformat() if ts else None
    latest_date = str(df["date"].max().date()) if not df.empty else None
    latest_value = float(df["value"].iloc[-1]) if not df.empty else None
    row_count = len(df) if not df.empty else 0

    today = datetime.now()
    days_since = -1
    status = "pending"
    if latest_date:
        latest_dt = datetime.strptime(latest_date, "%Y-%m-%d")
        days_since = (today - latest_dt).days
        expected = ind.get("expected_day", 15)
        # 当月已过发布日期且最新数据在本月 → fresh
        if today.day >= expected and latest_dt.month == today.month and latest_dt.year == today.year:
            status = "fresh"
        elif days_since <= 35:
            status = "fresh"
        elif days_since <= 60:
            status = "stale"
        else:
            status = "stale"

    live = ind.get("live", {}).get("source", "none")
    if df.empty:
        status = "error"
    elif live == "none" or (live != "none" and ts and row_count <= 40):
        status = "csv_fallback" if status not in ("error",) else status

    return SourceInfo(
        indicator_id=indicator_id,
        name=ind.get("name", ""),
        source_label=ind.get("source_label", ""),
        frequency=ind.get("frequency", ""),
        expected_day=ind.get("expected_day", 0),
        latest_date=latest_date,
        latest_value=latest_value,
        row_count=row_count,
        cached_at=cached_at,
        status=status,
        days_since_update=days_since,
    )


def get_freshness_summary() -> FreshnessSummary:
    """获取全局时效性汇总"""
    indicators = load_indicators()
    infos = [get_source_info(ind["id"]) for ind in indicators]
    total = len(infos)
    fresh = sum(1 for i in infos if i.status == "fresh")
    stale = sum(1 for i in infos if i.status == "stale")
    error = sum(1 for i in infos if i.status == "error")
    csv_fb = sum(1 for i in infos if i.status == "csv_fallback")

    ratio = fresh / total if total else 0
    health = "good" if ratio >= 0.7 else "fair" if ratio >= 0.4 else "poor"

    return FreshnessSummary(
        total=total, fresh=fresh, stale=stale, error=error,
        csv_fallback=csv_fb, last_refresh_time=_LAST_REFRESH_TIME,
        overall_health=health, indicators=infos,
    )


def refresh_all() -> FreshnessSummary:
    """并行拉取所有 AKShare 指标，单指标超时 15 秒跳过

    按顺序: ① AKShare 实时 → ② CSV 回退 → ③ 自动校验
    """
    global _LAST_REFRESH_TIME
    indicators = load_indicators()
    akshare_ids = [ind["id"] for ind in indicators
                   if ind.get("live", {}).get("source") == "akshare"]
    logger.info(f"并行刷新 {len(akshare_ids)} 个 AKShare 指标...")

    results: dict[str, pd.DataFrame] = {}

    def _fetch_one(ind_id: str) -> tuple[str, pd.DataFrame]:
        """单个指标获取（供线程池调用）"""
        df = _AKSHARE_FETCHER.fetch(ind_id)
        if df.empty:
            logger.warning(f"AKShare {ind_id} 无数据，CSV 回退")
            df = _CSV_FETCHER.fetch(ind_id)
        return ind_id, df

    with ThreadPoolExecutor(max_workers=5) as executor:
        fut_map = {executor.submit(_fetch_one, iid): iid for iid in akshare_ids}
        try:
            for fut in as_completed(fut_map, timeout=15):
                iid = fut_map[fut]
                try:
                    _, df = fut.result(timeout=0)
                    if not df.empty:
                        results[iid] = df
                except Exception as exc:
                    logger.error(f"刷新 {iid} 失败: {exc}，CSV 回退")
                    df_fb = _CSV_FETCHER.fetch(iid)
                    if not df_fb.empty:
                        results[iid] = df_fb
        except TimeoutError:
            logger.warning("并行刷新总体超时，已获取的结果将被保留")
            # 获取已完成的
            for fut in fut_map:
                if fut.done():
                    try:
                        iid, df = fut.result(timeout=0)
                        if not df.empty:
                            results[iid] = df
                    except Exception:
                        pass

    # 更新缓存
    now = time.time()
    for iid, df in results.items():
        _DATA_CACHE[iid] = df.copy()
        _CACHE_TIMESTAMPS[iid] = now

    # 未覆盖的指标用 CSV 补充
    for ind in indicators:
        iid = ind["id"]
        if iid not in results:
            if iid in _DATA_CACHE and not _is_cache_valid(iid):
                df = _CSV_FETCHER.fetch(iid)
            elif iid not in _DATA_CACHE:
                df = _CSV_FETCHER.fetch(iid)
            else:
                continue
            if not df.empty:
                _DATA_CACHE[iid] = df.copy()
                _CACHE_TIMESTAMPS[iid] = now

    _LAST_REFRESH_TIME = datetime.now().isoformat()
    logger.info(f"并行刷新完成，成功 {len(results)}/{len(akshare_ids)} 个 AKShare 指标")

    # 刷新后自动校验
    _run_validation()

    return get_freshness_summary()


def _run_validation():
    """运行刷新后数据校验"""
    try:
        from data.validators import validate_all
        issues = validate_all()
        if issues:
            logger.warning(f"校验发现 {len(issues)} 个问题")
            for iss in issues:
                logger.warning(f"  [{iss['indicator_id']}] {iss['message']}")
        else:
            logger.info("全部指标校验通过")
    except Exception as exc:
        logger.warning(f"校验跳过: {exc}")


def get_last_refresh_time() -> str | None:
    """返回最近一次 refresh_all 的时间"""
    return _LAST_REFRESH_TIME
