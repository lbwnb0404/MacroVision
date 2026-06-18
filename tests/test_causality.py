"""测试格兰杰因果检验"""
import pandas as pd
import pytest

from analytics.causality import granger_test


@pytest.fixture
def sample_data():
    """多列月度测试数据"""
    dates = pd.date_range(start="2020-01-01", periods=60, freq="MS")
    np = pytest.importorskip("numpy")
    # 模拟 m2 对 cpi 有滞后影响
    np.random.seed(42)
    cpi = [2.0]
    m2 = [8.0]
    for i in range(1, 60):
        m2.append(8.0 + 0.1 * i + np.random.normal(0, 0.5))
        cpi.append(cpi[-1] + 0.05 * m2[i - 1] + np.random.normal(0, 0.2))
    return pd.DataFrame({"date": dates, "cpi": cpi, "m2": m2})


class TestGranger:
    def test_granger_test_returns_df(self, sample_data):
        """格兰杰检验应返回 DataFrame"""
        df = sample_data.set_index("date")
        result = granger_test("m2", "cpi", df, maxlags=[1, 2, 3])
        assert len(result) > 0
        assert "lag" in result.columns
        assert "p-value" in result.columns

    def test_granger_missing_column(self, sample_data):
        """缺失列应返回空 DataFrame"""
        df = sample_data.set_index("date")
        result = granger_test("nonexist", "cpi", df)
        assert result.empty

    def test_granger_structure(self, sample_data):
        """结果应有 lag/F/p-value/结论 列"""
        df = sample_data.set_index("date")
        result = granger_test("m2", "cpi", df, maxlags=[1])
        assert "F-statistic" in result.columns
        assert "结论" in result.columns
