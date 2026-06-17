"""测试统计描述模块 — descriptors"""
import pandas as pd
import pytest

from analytics.descriptors import (
    basic_stats,
    correlation_matrix,
    mom_change,
    rolling_stats,
    yoy_change,
)


@pytest.fixture
def sample_df():
    """36 行的月度测试数据"""
    dates = pd.date_range(start="2022-06-01", periods=36, freq="MS")
    values = [float(1.0 + i * 0.5) for i in range(36)]  # 1.0, 1.5, 2.0, ...
    return pd.DataFrame({"date": dates, "value": values})


class TestBasicStats:
    def test_basic_stats_keys(self, sample_df):
        """基本统计量应包含所有关键字段"""
        stats = basic_stats(sample_df)
        assert "均值" in stats
        assert "标准差" in stats
        assert "最大值" in stats
        assert "最小值" in stats
        assert "最新值" in stats

    def test_basic_stats_values(self):
        """已知数据验证统计值"""
        df = pd.DataFrame({
            "date": pd.date_range("2023-01-01", periods=5, freq="MS"),
            "value": [1.0, 2.0, 3.0, 4.0, 5.0],
        })
        stats = basic_stats(df)
        assert stats["均值"] == 3.0
        assert stats["最小值"] == 1.0
        assert stats["最大值"] == 5.0
        assert stats["最新值"] == 5.0

    def test_empty_df(self):
        """空 DataFrame 应返回空字典"""
        df = pd.DataFrame(columns=["date", "value"])
        assert basic_stats(df) == {}


class TestRollingStats:
    def test_rolling_window(self, sample_df):
        """滚动窗口长度应正确"""
        result = rolling_stats(sample_df, window=6)
        assert len(result) == 36
        # 前 5 行滚动均值为 NaN
        assert result["滚动均值"].isna().sum() == 5

    def test_rolling_values(self):
        """简单数据验证滚动均值"""
        df = pd.DataFrame({
            "date": pd.date_range("2023-01-01", periods=4, freq="MS"),
            "value": [1, 2, 3, 4],
        })
        result = rolling_stats(df, window=2)
        assert result["滚动均值"].iloc[1] == 1.5
        assert result["滚动均值"].iloc[3] == 3.5


class TestMomChange:
    def test_mom_length(self, sample_df):
        """环比应比原数据少 1 个有效值（第一期 NaN）"""
        result = mom_change(sample_df)
        assert len(result) == 36
        assert result["环比(%)"].isna().sum() == 1


class TestYoYChange:
    def test_yoy_length(self, sample_df):
        """同比前 12 期应为 NaN"""
        result = yoy_change(sample_df)
        assert len(result) == 36
        assert result["同比(%)"].isna().sum() == 12

    def test_yoy_short_data(self):
        """不足 12 期的数据同比应全为 NaN"""
        df = pd.DataFrame({
            "date": pd.date_range("2023-01-01", periods=6, freq="MS"),
            "value": range(6),
        })
        result = yoy_change(df)
        assert result["同比(%)"].isna().all()


class TestCorrelation:
    def test_correlation_matrix(self, sample_df):
        """相关性矩阵应返回对称矩阵"""
        data = {"a": sample_df.copy(), "b": sample_df.copy()}
        # b 值取反，应高度负相关
        data["b"]["value"] = -data["b"]["value"]
        corr = correlation_matrix(data)
        assert corr.shape == (2, 2)
        assert abs(corr.loc["a", "a"] - 1.0) < 0.001
        assert abs(corr.loc["a", "b"] + 1.0) < 0.001
