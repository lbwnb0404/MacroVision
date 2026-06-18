"""VAR 模型 — 向量自回归 + 联合预测 + 脉冲响应图
依赖 statsmodels, 多指标联合建模
"""
import pandas as pd
import plotly.graph_objects as go
from loguru import logger


def fit_var(data_df: pd.DataFrame, endog: list[str] | None = None, maxlags: int = 4):
    """拟合 VAR 模型

    Args:
        data_df: 多列 DataFrame（date 索引 + 多列指标值）
        endog: 内生变量列表，None 则使用全部数值列
        maxlags: 最大滞后阶数

    Returns:
        fitted VAR model
    """
    try:
        from statsmodels.tsa.api import VAR

        df = data_df.copy()
        if endog:
            df = df[[c for c in endog if c in df.columns]]
        # 去缺失值
        df = df.dropna()
        if len(df) < maxlags + 5:
            logger.warning(f"数据不足 {maxlags + 5} 行，无法拟合 VAR")
            return None

        model = VAR(df)
        result = model.fit(maxlags=maxlags, ic="aic")
        logger.info(f"VAR 拟合完成: 阶数={result.k_ar}, 变量={list(df.columns)}, 样本={len(df)}")
        return result
    except Exception as exc:
        logger.error(f"VAR 拟合失败: {exc}")
        return None


def forecast_var(model, steps: int = 12) -> pd.DataFrame:
    """VAR 联合预测

    Args:
        model: 已拟合的 VAR 模型
        steps: 预测步数

    Returns:
        DataFrame: 各变量的预测值
    """
    try:
        if model is None:
            return pd.DataFrame()
        lag_order = model.k_ar
        last_obs = model.endog[-lag_order:]
        forecast = model.forecast(last_obs, steps=steps)
        cols = model.names if hasattr(model, "names") else [f"var{i}" for i in range(forecast.shape[1])]
        # 推断日期
        if hasattr(model, "dates") and len(model.dates) > 0:
            last_date = model.dates[-1]
        else:
            from datetime import datetime
            last_date = pd.Timestamp(datetime.now())
        dates = pd.date_range(start=last_date + pd.DateOffset(months=1), periods=steps, freq="MS")
        result = pd.DataFrame(forecast, index=dates, columns=cols)
        logger.info(f"VAR 预测完成: {steps} 期, {len(cols)} 变量")
        return result
    except Exception as exc:
        logger.error(f"VAR 预测失败: {exc}")
        return pd.DataFrame()


def plot_irf(model, impulse: str = "m2", response: str = "cpi", periods: int = 12) -> go.Figure:
    """生成脉冲响应图（Plotly）

    Args:
        model: 已拟合的 VAR 模型
        impulse: 冲击变量
        response: 响应变量
        periods: 响应期数

    Returns:
        Plotly Figure
    """
    fig = go.Figure()
    if model is None:
        fig.update_layout(title="VAR 模型未拟合", template="plotly_dark")
        return fig
    try:
        irf = model.irf(periods=periods)
        impulse_idx = model.names.index(impulse) if impulse in model.names else 0
        response_idx = model.names.index(response) if response in model.names else 1
        irf_values = irf.irfs[:, impulse_idx, response_idx]
        se = irf.stderr()[:, impulse_idx, response_idx]
        lower = irf_values - 1.96 * se
        upper = irf_values + 1.96 * se

        fig.add_trace(go.Scatter(
            x=list(range(periods + 1)), y=irf_values,
            mode="lines+markers", name="脉冲响应",
            line=dict(color="#00d4aa", width=2)))
        fig.add_trace(go.Scatter(
            x=list(range(periods + 1)) + list(range(periods + 1))[::-1],
            y=list(upper) + list(lower)[::-1],
            fill="toself", fillcolor="rgba(0,212,170,0.15)",
            line=dict(width=0), name="95% 置信区间"))
        fig.add_hline(y=0, line_dash="dash", line_color="#6b7280", opacity=0.5)
        fig.update_layout(
            title=f"脉冲响应: {impulse} → {response}",
            template="plotly_dark",
            paper_bgcolor="#1a1f2e", plot_bgcolor="#1a1f2e",
            font=dict(color="#e5e7eb"),
            xaxis=dict(title="期数", gridcolor="#2d3748"),
            yaxis=dict(title="响应值", gridcolor="#2d3748"),
            margin=dict(l=40, r=20, t=40, b=40),
        )
    except Exception as exc:
        logger.warning(f"脉冲响应图绘制失败: {exc}")
        fig.update_layout(title="脉冲响应生成失败", template="plotly_dark")
    return fig
