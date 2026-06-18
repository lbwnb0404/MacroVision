"""测试 SQLite 持久化缓存模块 — cache_db"""
import pandas as pd
import pytest

from data.storage.cache_db import (
    all_cache_ages,
    cache_age,
    clear_forecast_cache,
    delete_data_cache,
    init_db,
    read_data_cache,
    read_forecast_cache,
    write_data_cache,
    write_forecast_cache,
)


class TestDataCache:
    """测试数据缓存读写"""

    def setup_method(self):
        init_db()
        delete_data_cache("test_indicator")

    def test_write_and_read(self):
        """写入后应能读出相同数据"""
        df = pd.DataFrame({"date": ["2024-01-01", "2024-02-01"], "value": [1.0, 2.0]})
        df["date"] = pd.to_datetime(df["date"])
        write_data_cache("test_indicator", df)
        result = read_data_cache("test_indicator")
        assert result is not None
        assert len(result) == 2
        assert result["value"].iloc[-1] == 2.0

    def test_cache_age(self):
        """缓存写入后应有年龄"""
        df = pd.DataFrame({"date": ["2024-01-01"], "value": [1.0]})
        df["date"] = pd.to_datetime(df["date"])
        write_data_cache("test_indicator", df)
        age = cache_age("test_indicator")
        assert age is not None
        assert isinstance(age, int)

    def test_cache_miss(self):
        """不存在的指标返回 None"""
        assert read_data_cache("nonexistent") is None

    def test_delete(self):
        """删除后应不可读"""
        df = pd.DataFrame({"date": ["2024-01-01"], "value": [1.0]})
        write_data_cache("test_indicator", df)
        delete_data_cache("test_indicator")
        assert read_data_cache("test_indicator") is None

    def test_all_cache_ages(self):
        """all_cache_ages 应返回全部指标年龄"""
        ages = all_cache_ages()
        assert isinstance(ages, dict)


class TestForecastCache:
    """测试预测缓存"""

    def setup_method(self):
        init_db()
        clear_forecast_cache()

    def test_forecast_write_and_read(self):
        """预测缓存写入后应能读取"""
        df = pd.DataFrame({
            "date": ["2024-01-01", "2024-02-01"],
            "预测值": [1.0, 2.0],
            "置信下限": [0.5, 1.5],
            "置信上限": [1.5, 2.5],
        })
        df["date"] = pd.to_datetime(df["date"])
        write_forecast_cache("test_indicator", 12, df)
        result = read_forecast_cache("test_indicator", 12)
        assert result is not None
        assert len(result) == 2
        assert "预测值" in result.columns

    def test_forecast_diff_periods(self):
        """不同预测期数的缓存应独立"""
        df6 = pd.DataFrame({"date": ["2024-01-01"], "预测值": [1.0], "置信下限": [0.5], "置信上限": [1.5]})
        df12 = pd.DataFrame({"date": ["2024-01-01"], "预测值": [2.0], "置信下限": [1.0], "置信上限": [3.0]})
        df6["date"] = pd.to_datetime(df6["date"])
        df12["date"] = pd.to_datetime(df12["date"])
        write_forecast_cache("test", 6, df6)
        write_forecast_cache("test", 12, df12)
        r6 = read_forecast_cache("test", 6)
        r12 = read_forecast_cache("test", 12)
        assert r6["预测值"].iloc[0] == 1.0
        assert r12["预测值"].iloc[0] == 2.0

    def test_forecast_clear(self):
        """清除后应不可读"""
        df = pd.DataFrame({"date": ["2024-01-01"], "预测值": [1.0], "置信下限": [0.5], "置信上限": [1.5]})
        df["date"] = pd.to_datetime(df["date"])
        write_forecast_cache("test", 6, df)
        clear_forecast_cache("test")
        assert read_forecast_cache("test", 6) is None
