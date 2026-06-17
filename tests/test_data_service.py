"""测试数据服务统一接口 — data_service"""
import pandas as pd
import pytest

from data.data_service import (
    clear_cache,
    get_all_data,
    get_data,
    get_indicator,
    load_indicators,
)


class TestLoadIndicators:
    """测试指标定义加载"""

    def test_load_count(self):
        """应加载 10 个指标"""
        inds = load_indicators()
        assert len(inds) == 10

    def test_load_structure(self):
        """每个指标应有 id/name/frequency/unit 字段"""
        for ind in load_indicators():
            assert "id" in ind
            assert "name" in ind
            assert "frequency" in ind
            assert "unit" in ind

    def test_get_indicator_found(self):
        """按 ID 能找到已有指标"""
        ind = get_indicator("cpi")
        assert ind is not None
        assert ind["name"] == "居民消费价格指数"

    def test_get_indicator_not_found(self):
        """不存在的 ID 返回 None"""
        assert get_indicator("not_exist") is None


class TestGetData:
    """测试数据获取"""

    def test_get_monthly(self):
        """月度指标 CPI 应返回实时数据"""
        df = get_data("cpi", force_refresh=True)
        assert len(df) > 0
        assert list(df.columns) == ["date", "value"]

    def test_get_quarterly(self):
        """季度指标 GDP 应返回实时数据"""
        df = get_data("gdp", force_refresh=True)
        assert len(df) > 0

    def test_get_missing(self):
        """不存在的指标返回空 DataFrame"""
        df = get_data("not_exist")
        assert df.empty
        assert list(df.columns) == ["date", "value"]

    def test_cache_works(self):
        """第二次获取应走缓存（数据一致）"""
        clear_cache()
        df1 = get_data("cpi")
        df2 = get_data("cpi")  # 应命中缓存
        pd.testing.assert_frame_equal(df1, df2)


class TestGetAllData:
    """测试批量获取"""

    def test_all_data(self):
        """应返回全部指标的数据"""
        all_data = get_all_data()
        assert len(all_data) >= 10  # 至少原 10 个指标
        assert "cpi" in all_data
        assert "gdp" in all_data
        assert "unemployment" in all_data

    def test_clear_cache(self):
        """清空缓存后应重新读取"""
        get_data("cpi")
        clear_cache()
        assert "cpi" not in get_data.__globals__.get("_data_cache", {})
