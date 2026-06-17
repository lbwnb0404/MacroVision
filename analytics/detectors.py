"""异常检测模块 — 3σ + IQR 双方法
输入: (date, value) 标准 DataFrame
输出: 标记异常点的 DataFrame
"""
import pandas as pd
from loguru import logger


def detect_3sigma(df: pd.DataFrame, n_sigma: float = 3.0) -> pd.DataFrame:
    """3σ 法检测异常: 超过均值 ± n_sigma*标准差 的点标为异常

    Args:
        df: (date, value) 标准格式
        n_sigma: 标准差倍数，默认 3

    Returns:
        新增 is_anomaly 列的 DataFrame
    """
    try:
        result = df[["date", "value"]].copy()
        mean = result["value"].mean()
        std = result["value"].std()
        upper = mean + n_sigma * std
        lower = mean - n_sigma * std
        result["is_anomaly"] = (result["value"] > upper) | (result["value"] < lower)
        result["异常方法"] = "3σ"
        n_anomalies = result["is_anomaly"].sum()
        logger.info(f"3σ 检测完成: {n_anomalies}/{len(result)} 个异常点 (mean={mean:.2f}, σ={std:.2f})")
        return result
    except Exception as exc:
        logger.error(f"3σ 异常检测失败: {exc}")
        return df.assign(is_anomaly=False, 异常方法="3σ")


def detect_iqr(df: pd.DataFrame, multiplier: float = 1.5) -> pd.DataFrame:
    """IQR 法检测异常: 超过 Q1 - 1.5*IQR / Q3 + 1.5*IQR 的点标为异常

    Args:
        df: (date, value) 标准格式
        multiplier: IQR 倍数，默认 1.5

    Returns:
        新增 is_anomaly 列的 DataFrame
    """
    try:
        result = df[["date", "value"]].copy()
        q1 = result["value"].quantile(0.25)
        q3 = result["value"].quantile(0.75)
        iqr_val = q3 - q1
        upper = q3 + multiplier * iqr_val
        lower = q1 - multiplier * iqr_val
        result["is_anomaly"] = (result["value"] > upper) | (result["value"] < lower)
        result["异常方法"] = "IQR"
        n_anomalies = result["is_anomaly"].sum()
        logger.info(f"IQR 检测完成: {n_anomalies}/{len(result)} 个异常点 (Q1={q1:.2f}, Q3={q3:.2f})")
        return result
    except Exception as exc:
        logger.error(f"IQR 异常检测失败: {exc}")
        return df.assign(is_anomaly=False, 异常方法="IQR")


def health_score(df: pd.DataFrame) -> float:
    """计算指标健康度: 异常比例越低越健康，满分 100

    Returns:
        0-100 的评分，100 表示无异常
    """
    try:
        # 综合两种方法
        sigma_result = detect_3sigma(df)
        iqr_result = detect_iqr(df)
        n_total = len(sigma_result)
        n_anomalies = sigma_result["is_anomaly"].sum() + iqr_result["is_anomaly"].sum()
        # 取并集避免重复计数
        combined = sigma_result["is_anomaly"] | iqr_result["is_anomaly"]
        n_union = combined.sum()
        score = round((1 - n_union / n_total) * 100, 1)
        logger.info(f"健康度评分: {score} (异常 {n_union}/{n_total})")
        return score
    except Exception as exc:
        logger.error(f"健康度计算失败: {exc}")
        return 0.0
