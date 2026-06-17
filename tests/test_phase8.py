"""测试 Phase 8: 预测周期 / 新指标 / 事件加载"""
import pandas as pd
import pytest

from analytics.forecasters import forecast as prophet_forecast
from data.data_service import get_data
from data.events.event_loader import get_event_types, get_events_for_range, load_events


class TestForecastPeriods:
    """测试 Prophet 预测周期参数"""

    @pytest.fixture
    def sample_df(self):
        dates = pd.date_range(start="2020-01-01", periods=36, freq="MS")
        values = [1.0 + 0.1 * i for i in range(36)]
        return pd.DataFrame({"date": dates, "value": values})

    def test_forecast_default_periods(self, sample_df):
        """默认预测 12 期"""
        result = prophet_forecast(sample_df)
        assert len(result) == 36 + 12  # 36 历史 + 12 未来

    def test_forecast_6_periods(self, sample_df):
        """支持 6 期预测"""
        result = prophet_forecast(sample_df, periods=6)
        assert len(result) == 36 + 6

    def test_forecast_24_periods(self, sample_df):
        """支持 24 期预测"""
        result = prophet_forecast(sample_df, periods=24)
        assert len(result) == 36 + 24


class TestNewIndicators:
    """测试 Phase 8 新增指标"""

    def test_lpr_1y_available(self):
        """1年期LPR应能获取实时数据"""
        df = get_data("lpr_1y", force_refresh=True)
        assert len(df) > 0
        assert df["value"].iloc[-1] > 0  # 利率应为正数

    def test_lpr_5y_available(self):
        """5年期LPR应能获取数据"""
        df = get_data("lpr_5y", force_refresh=True)
        assert len(df) > 0

    def test_usdcny_available(self):
        """美元兑人民币汇率应能获取数据"""
        df = get_data("usdcny", force_refresh=True)
        assert len(df) > 0
        # 汇率应在合理范围（6.0-8.0 CNY/USD，但AKShare返回值*100）
        val = df["value"].iloc[-1]
        assert 600 < val < 900


class TestEvents:
    """测试政策事件加载"""

    def test_load_events(self):
        """应加载 30 条政策事件"""
        df = load_events()
        assert len(df) >= 25
        assert "date" in df.columns
        assert "importance" in df.columns

    def test_get_events_for_range(self):
        """时间范围过滤应有效"""
        events = get_events_for_range("2024-01-01", "2024-12-31")
        assert len(events) > 0
        assert all(events["date"] >= "2024-01-01")
        assert all(events["date"] <= "2024-12-31")

    def test_get_event_types(self):
        """应有多个事件类型"""
        types = get_event_types()
        assert len(types) >= 3
        assert "lpr_adjust" in types
        assert "rrr_cut" in types

    def test_range_no_events(self):
        """无事件的时间范围返回空"""
        events = get_events_for_range("2010-01-01", "2010-12-31")
        assert len(events) == 0
