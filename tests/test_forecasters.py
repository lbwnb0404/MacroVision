"""测试预测模块 — forecasters"""
import pandas as pd
import pytest

from analytics.forecasters import _detect_freq, forecast


@pytest.fixture
def monthly_df():
    """36 个月的月度数据"""
    dates = pd.date_range(start="2022-06-01", periods=36, freq="MS")
    values = [1.0 + 0.1 * i + (i % 12) * 0.05 for i in range(36)]
    return pd.DataFrame({"date": dates, "value": values})


@pytest.fixture
def quarterly_df():
    """12 个季度的数据"""
    dates = pd.date_range(start="2022-07-01", periods=12, freq="QS")
    values = [4.0 + 0.1 * i for i in range(12)]
    return pd.DataFrame({"date": dates, "value": values})


class TestDetectFreq:
    def test_monthly_freq(self, monthly_df):
        """月度数据应检测为 MS"""
        assert _detect_freq(monthly_df) == "MS"

    def test_quarterly_freq(self, quarterly_df):
        """季度数据应检测为 QS"""
        assert _detect_freq(quarterly_df) == "QS"


class TestForecast:
    def test_forecast_shape(self, monthly_df):
        """预测应返回 future + history 总和行数"""
        result = forecast(monthly_df, periods=6)
        # 36 历史 + 6 未来 = 42 行
        assert len(result) == 42
        assert list(result.columns) == ["date", "预测值", "置信下限", "置信上限"]

    def test_forecast_default_12(self, monthly_df):
        """默认预测 12 期"""
        result = forecast(monthly_df)
        assert len(result) == 48  # 36 + 12

    def test_forecast_quarterly(self, quarterly_df):
        """季度数据预测应正常"""
        result = forecast(quarterly_df, periods=4)
        assert len(result) == 16  # 12 + 4
        assert not result.empty

    def test_forecast_future_in_future(self, monthly_df):
        """未来预测行的日期应大于历史最后日期"""
        result = forecast(monthly_df, periods=6)
        last_hist = monthly_df["date"].max()
        future = result[result["date"] > last_hist]
        assert len(future) == 6

    def test_forecast_empty_df(self):
        """空 DataFrame 应返回空结果"""
        df = pd.DataFrame(columns=["date", "value"])
        result = forecast(df)
        assert result.empty
