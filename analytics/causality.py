"""格兰杰因果检验 — 检验两个时间序列的因果关系
使用 statsmodels.tsa.stattools.grangercausalitytests
"""
import pandas as pd
from loguru import logger


def granger_test(x: str, y: str, data_df: pd.DataFrame,
                 maxlags: list[int] | None = None) -> pd.DataFrame:
    """格兰杰因果检验

    Args:
        x: 自变量（格兰杰原因）
        y: 因变量
        data_df: 多列 DataFrame（含 x, y 列）
        maxlags: 滞后阶数列表，默认 [1,2,3,4,6]

    Returns:
        DataFrame: lag | F-statistic | p-value | 结论
    """
    try:
        from statsmodels.tsa.stattools import grangercausalitytests

        if maxlags is None:
            maxlags = [1, 2, 3, 4, 6]

        if x not in data_df.columns or y not in data_df.columns:
            logger.warning(f"列 {x} 或 {y} 不在数据中")
            return pd.DataFrame(columns=["lag", "F-statistic", "p-value", "结论"])

        df = data_df[[x, y]].dropna()
        if len(df) < max(maxlags) + 5:
            logger.warning(f"数据不足 {max(maxlags) + 5} 行")
            return pd.DataFrame(columns=["lag", "F-statistic", "p-value", "结论"])

        result = grangercausalitytests(df, maxlag=max(maxlags), verbose=False)

        records = []
        for lag in maxlags:
            if lag in result:
                ftest = result[lag][0]["ssr_ftest"]
                f_stat = ftest[0]
                p_val = ftest[1]
                sig = "显著" if p_val < 0.05 else "不显著"
                records.append({
                    "lag": lag,
                    "F-statistic": round(f_stat, 4),
                    "p-value": round(p_val, 4),
                    "结论": sig,
                })

        result_df = pd.DataFrame(records)
        logger.info(f"格兰杰因果检验: {x} → {y}, {len(result_df)} 个滞后阶数检验完成")
        return result_df
    except Exception as exc:
        logger.error(f"格兰杰因果检验失败: {exc}")
        return pd.DataFrame(columns=["lag", "F-statistic", "p-value", "结论"])
