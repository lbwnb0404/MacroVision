"""测试数据获取器模块 — BaseFetcher + CSVFetcher"""
from pathlib import Path

import pandas as pd
import pytest

from data.fetchers.base_fetcher import BaseFetcher
from data.fetchers.csv_fetcher import CSVFetcher

TEST_DIR = Path(__file__).resolve().parent.parent


class TestBaseFetcher:
    """测试基类标准化逻辑"""

    def test_normalize_standard_cols(self):
        """标准列名 date/value 应保留"""
        raw = pd.DataFrame({"date": ["2023-01-01", "2023-02-01"], "value": [1.0, 2.0]})
        result = BaseFetcher._normalize(raw, "test")
        assert list(result.columns) == ["date", "value"]
        assert len(result) == 2

    def test_normalize_auto_rename(self):
        """自动识别 date_col/value_col 并重命名"""
        raw = pd.DataFrame({"date_col": ["2023-01-01"], "value_col": [1.5]})
        result = BaseFetcher._normalize(raw, "test")
        assert list(result.columns) == ["date", "value"]

    def test_normalize_drop_bad_rows(self):
        """无效日期/数值行应被丢弃"""
        raw = pd.DataFrame({
            "date": ["2023-01-01", "bad_date", "2023-03-01"],
            "value": [1.0, 2.0, "not_a_number"],
        })
        result = BaseFetcher._normalize(raw, "test")
        assert len(result) == 1
        assert result["value"].iloc[0] == 1.0

    def test_normalize_sort(self):
        """结果应按时序排序"""
        raw = pd.DataFrame({
            "date": ["2023-03-01", "2023-01-01", "2023-02-01"],
            "value": [3.0, 1.0, 2.0],
        })
        result = BaseFetcher._normalize(raw, "test")
        assert result["value"].tolist() == [1.0, 2.0, 3.0]

    def test_empty_df(self):
        """空 DataFrame 应直接返回"""
        raw = pd.DataFrame()
        result = BaseFetcher._normalize(raw, "test")
        assert result.empty


class TestCSVFetcher:
    """测试 CSV 文件读取"""

    def setup_method(self):
        self.fetcher = CSVFetcher(data_dir=TEST_DIR / "data" / "csv")

    def test_fetch_existing(self):
        """读取已有的 CSV 应返回带 date/value 的 DataFrame"""
        fetcher = CSVFetcher(data_dir=TEST_DIR / "data" / "csv")
        df = fetcher.fetch("cpi")
        assert not df.empty
        assert list(df.columns) == ["date", "value"]
        assert df["date"].dtype.kind == "M"  # datetime64

    def test_fetch_missing(self):
        """不存在的 CSV 应返回空 DataFrame"""
        df = self.fetcher.fetch("nonexistent")
        assert df.empty
        assert list(df.columns) == ["date", "value"]

    def test_fetch_empty_csv(self, tmp_path):
        """空 CSV 文件应优雅处理"""
        empty_csv = tmp_path / "empty.csv"
        empty_csv.write_text("date,value\n", encoding="utf-8")
        fetcher = CSVFetcher(data_dir=tmp_path)
        df = fetcher.fetch("empty")
        assert df.empty
