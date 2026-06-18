"""统计描述模块 — 均值/方差/滚动窗口/环比/同比/相关性矩阵
输入: 均为 (date, value) 标准格式的 DataFrame
"""
import pandas as pd
from loguru import logger


def basic_stats(df: pd.DataFrame) -> dict:
    """计算指标的基本统计量: 均值/中位数/标准差/最大/最小/最新值"""
    try:
        values = df["value"]
        result = {
            "均值": round(values.mean(), 2),
            "中位数": round(values.median(), 2),
            "标准差": round(values.std(), 2),
            "最小值": round(values.min(), 2),
            "最大值": round(values.max(), 2),
            "最新值": round(values.iloc[-1], 2),
            "样本量": len(values),
        }
        logger.debug(f"基本统计量计算完毕，共 {len(values)} 个样本")
        return result
    except Exception as exc:
        logger.error(f"基本统计量计算失败: {exc}")
        return {}


def rolling_stats(df: pd.DataFrame, window: int = 6) -> pd.DataFrame:
    """滚动统计: 滚动均值 + 滚动标准差，window 为窗口期数"""
    try:
        result = df[["date", "value"]].copy()
        result["滚动均值"] = result["value"].rolling(window).mean()
        result["滚动标准差"] = result["value"].rolling(window).std()
        num_cols = ["value", "滚动均值", "滚动标准差"]
        result[num_cols] = result[num_cols].round(2)
        logger.info(f"滚动统计完成 (window={window})，返回 {len(result)} 行")
        return result
    except Exception as exc:
        logger.error(f"滚动统计失败: {exc}")
        return pd.DataFrame()


def mom_change(df: pd.DataFrame) -> pd.DataFrame:
    """环比变化率: (本期 - 上期) / 上期 * 100 (%)"""
    try:
        result = df[["date", "value"]].copy()
        result["环比(%)"] = result["value"].pct_change() * 100
        result["环比(%)"] = result["环比(%)"].round(2)
        logger.info(f"环比计算完成，返回 {len(result)} 行")
        return result
    except Exception as exc:
        logger.error(f"环比计算失败: {exc}")
        return pd.DataFrame()


def yoy_change(df: pd.DataFrame) -> pd.DataFrame:
    """同比变化率: (本期 - 上年同期) / 上年同期 * 100 (%)，要求≥12 期"""
    try:
        result = df[["date", "value"]].copy()
        result["同比(%)"] = result["value"].pct_change(periods=12) * 100
        result["同比(%)"] = result["同比(%)"].round(2)
        logger.info(f"同比计算完成，返回 {len(result)} 行")
        return result
    except Exception as exc:
        logger.error(f"同比计算失败: {exc}")
        return pd.DataFrame()


def correlation_matrix(data_dict: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """多指标相关性矩阵，输入 {indicator_id: DataFrame}"""
    try:
        combined = {}
        for ind_id, df in data_dict.items():
            # 取每个指标的最新 N 期对齐
            combined[ind_id] = df.set_index("date")["value"]
        aligned = pd.DataFrame(combined).dropna()
        if aligned.empty:
            logger.warning("无重叠时间范围，无法计算相关性")
            return pd.DataFrame()
        corr = aligned.corr().round(3)
        logger.info(f"相关性矩阵计算完成，{len(corr)}×{len(corr)}")
        return corr
    except Exception as exc:
        logger.error(f"相关性矩阵计算失败: {exc}")
        return pd.DataFrame()
