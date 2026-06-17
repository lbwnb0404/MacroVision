"""测试异常检测模块 — detectors"""
import pandas as pd
import pytest

from analytics.detectors import detect_3sigma, detect_iqr, health_score


@pytest.fixture
def normal_df():
    """正常数据（无异常）"""
    dates = pd.date_range(start="2023-01-01", periods=20, freq="MS")
    values = [5.0 + (i % 5) * 0.1 for i in range(20)]  # 5.0-5.4 小幅波动
    return pd.DataFrame({"date": dates, "value": values})


@pytest.fixture
def outlier_df():
    """含异常值的数据"""
    dates = pd.date_range(start="2023-01-01", periods=20, freq="MS")
    values = [5.0] * 20
    values[5] = 100.0  # 明显异常
    values[15] = -50.0  # 明显异常
    return pd.DataFrame({"date": dates, "value": values})


class TestDetect3Sigma:
    def test_no_outliers(self, normal_df):
        """正常数据应无异常点"""
        result = detect_3sigma(normal_df)
        assert result["is_anomaly"].sum() == 0

    def test_finds_outliers(self, outlier_df):
        """含异常值数据应检测到异常"""
        result = detect_3sigma(outlier_df, n_sigma=2.0)
        assert result["is_anomaly"].sum() >= 2

    def test_adds_method_column(self, normal_df):
        """输出应包含 异常方法 列"""
        result = detect_3sigma(normal_df)
        assert "异常方法" in result.columns
        assert result["异常方法"].iloc[0] == "3σ"


class TestDetectIQR:
    def test_no_outliers(self, normal_df):
        """正常数据应无异常点（IQR 对小幅波动较敏感）"""
        result = detect_iqr(normal_df)
        assert result["is_anomaly"].sum() == 0

    def test_finds_outliers(self, outlier_df):
        """含异常值数据应检测到异常"""
        result = detect_iqr(outlier_df)
        assert result["is_anomaly"].sum() >= 2

    def test_adds_method_column(self, normal_df):
        """输出应包含 异常方法 列"""
        result = detect_iqr(normal_df)
        assert "异常方法" in result.columns
        assert result["异常方法"].iloc[0] == "IQR"


class TestHealthScore:
    def test_healthy_score(self, normal_df):
        """正常数据健康度应为 100"""
        score = health_score(normal_df)
        assert score == 100.0

    def test_low_score(self, outlier_df):
        """含异常值数据健康度应低于 100"""
        score = health_score(outlier_df)
        assert score < 100.0
