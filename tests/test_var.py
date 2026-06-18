"""测试 VAR 模型"""
import pandas as pd
import pytest

from analytics.var import fit_var, forecast_var, plot_irf


@pytest.fixture
def sample_data():
    """多列月度测试数据"""
    dates = pd.date_range(start="2020-01-01", periods=48, freq="MS")
    np = pytest.importorskip("numpy")
    return pd.DataFrame({
        "date": dates,
        "cpi": [1.0 + 0.05 * i + np.random.normal(0, 0.2) for i in range(48)],
        "m2": [8.0 + 0.02 * i + np.random.normal(0, 0.3) for i in range(48)],
        "pmi": [50.0 + 0.01 * i + np.random.normal(0, 1.0) for i in range(48)],
    })


class TestVAR:
    def test_fit_var(self, sample_data):
        """VAR 拟合应返回模型"""
        df = sample_data.set_index("date")
        model = fit_var(df, endog=["cpi", "m2", "pmi"], maxlags=2)
        assert model is not None
        assert hasattr(model, "k_ar")

    def test_forecast_var(self, sample_data):
        """VAR 预测应返回 DataFrame"""
        df = sample_data.set_index("date")
        model = fit_var(df, endog=["cpi", "m2"], maxlags=2)
        fcst = forecast_var(model, steps=6)
        assert len(fcst) == 6
        assert "cpi" in fcst.columns

    def test_plot_irf_returns_figure(self, sample_data):
        """脉冲响应图应返回 Plotly Figure"""
        df = sample_data.set_index("date")
        model = fit_var(df, endog=["cpi", "m2"], maxlags=2)
        fig = plot_irf(model, impulse="m2", response="cpi")
        assert fig is not None
        assert len(fig.data) > 0
