"""Prophet 预测模块 — 自动频率检测 + 中国节假日 + 未来 6 月预测
输入: (date, value) 标准 DataFrame，自动转为 Prophet 所需的 (ds, y)
"""
import pandas as pd
from loguru import logger
from prophet import Prophet


# 中国法定节假日（2018-2027 年），用于 Prophet 回归因子
# 格式: 'YYYY-MM-DD'，仅含固定日期；春节等农历节日由 Prophet 的 seasonality 捕捉
_CN_HOLIDAYS = [
    # 元旦
    "2018-01-01", "2019-01-01", "2020-01-01", "2021-01-01", "2022-01-01",
    "2023-01-01", "2024-01-01", "2025-01-01", "2026-01-01", "2027-01-01",
    # 劳动节
    "2018-05-01", "2019-05-01", "2020-05-01", "2021-05-01", "2022-05-01",
    "2023-05-01", "2024-05-01", "2025-05-01", "2026-05-01", "2027-05-01",
    # 国庆节
    "2018-10-01", "2019-10-01", "2020-10-01", "2021-10-01", "2022-10-01",
    "2023-10-01", "2024-10-01", "2025-10-01", "2026-10-01", "2027-10-01",
]

# 春节日期（近 10 年，影响 1-2 月经济活动）
_CNY_DATES = [
    "2018-02-16", "2019-02-05", "2020-01-25", "2021-02-12", "2022-02-01",
    "2023-01-22", "2024-02-10", "2025-01-29", "2026-02-17", "2027-02-06",
]
# 春节前后各 3 天也纳入假期影响
_CNY_WINDOW = [
    pd.date_range(start=d, periods=7, freq="D")
    for d in _CNY_DATES
]


def _build_holidays() -> pd.DataFrame:
    """构建 Prophet 节假日 DataFrame（元旦/劳动节/国庆/春节）"""
    holiday_list = []
    for d in _CN_HOLIDAYS:
        holiday_list.append({"ds": d, "holiday": "法定节假日", "lower_window": 0, "upper_window": 0})
    for window in _CNY_WINDOW:
        for d in window:
            holiday_list.append({"ds": d.strftime("%Y-%m-%d"), "holiday": "春节", "lower_window": 0, "upper_window": 0})
    df = pd.DataFrame(holiday_list).drop_duplicates(subset=["ds"]).sort_values("ds")
    return df


_HOLIDAYS_DF = _build_holidays()


def _detect_freq(df: pd.DataFrame) -> str:
    """从日期间隔自动推断频率（'D'/'MS'/'QS' 等）"""
    diffs = df["date"].diff().dropna()
    if diffs.empty:
        return "D"
    avg_diff = diffs.iloc[:5].mean()
    if avg_diff >= pd.Timedelta(days=80):
        return "QS"
    if avg_diff >= pd.Timedelta(days=25):
        return "MS"
    return "D"


def forecast(df: pd.DataFrame, periods: int = 12) -> pd.DataFrame:
    """Prophet 预测: 自动检测频率 + 中国节假日 + 未来 periods 期
    相同参数结果缓存在 SQLite，避免重复计算

    Args:
        df: (date, value) 标准 DataFrame
        periods: 预测期数，支持 6 / 12 / 24，默认 12

    Returns:
        DataFrame 列: date, 预测值, 置信下限, 置信上限
    """
    # 尝试从缓存读取
    from data.storage.cache_db import read_forecast_cache, write_forecast_cache
    if "indicator_id" in df.attrs:
        cached = read_forecast_cache(df.attrs["indicator_id"], periods)
        if cached is not None:
            return cached
    try:
        freq = _detect_freq(df)
        logger.info(f"检测到频率: {freq}，预测 {periods} 期")

        # 准备 Prophet 数据 (ds, y)
        prophet_df = df.rename(columns={"date": "ds", "value": "y"})
        prophet_df["ds"] = pd.to_datetime(prophet_df["ds"])

        # 配置 Prophet
        model = Prophet(
            yearly_seasonality=True,
            weekly_seasonality=(freq == "D"),
            daily_seasonality=False,
            holidays=_HOLIDAYS_DF,
            seasonality_mode="multiplicative",
            interval_width=0.80,  # 80% 置信区间
        )
        model.add_country_holidays("CN")  # 中国内置节假日
        model.fit(prophet_df)

        # 构建未来日期
        future = model.make_future_dataframe(periods=periods, freq=freq)
        forecast_result = model.predict(future)

        # 提取关键列
        result = forecast_result[["ds", "yhat", "yhat_lower", "yhat_upper"]].copy()
        result.columns = ["date", "预测值", "置信下限", "置信上限"]
        result["date"] = pd.to_datetime(result["date"])
        num_cols = ["预测值", "置信下限", "置信上限"]
        result[num_cols] = result[num_cols].round(2)

        logger.info(f"预测完成，返回 {len(result)} 行（含历史 {len(df)} 期 + 未来 {periods} 期）")
        # 写入预测缓存
        if "indicator_id" in df.attrs:
            write_forecast_cache(df.attrs["indicator_id"], periods, result)
        return result

    except Exception as exc:
        logger.error(f"预测失败: {exc}")
        return pd.DataFrame(columns=["date", "预测值", "置信下限", "置信上限"])
