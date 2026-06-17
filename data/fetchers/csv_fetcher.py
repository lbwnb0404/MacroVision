"""CSV 数据获取器 — Phase 1-4 使用内置示例数据
文件名约定: data/csv/{indicator_id}.csv
CSV 列: date, value
"""
from pathlib import Path

import pandas as pd
from loguru import logger

from data.fetchers.base_fetcher import BaseFetcher


class CSVFetcher(BaseFetcher):
    """从本地 CSV 文件读取经济指标数据"""

    def __init__(self, data_dir: str | Path = "data/csv"):
        super().__init__(data_dir)

    def fetch_raw(self, indicator_id: str, **kwargs) -> pd.DataFrame:
        """从 {data_dir}/{indicator_id}.csv 读取数据"""
        csv_path = self.data_dir / f"{indicator_id}.csv"
        if not csv_path.exists():
            logger.warning(f"CSV 文件不存在: {csv_path}")
            return pd.DataFrame()
        try:
            df = pd.read_csv(csv_path, encoding="utf-8")
            logger.debug(f"从 {csv_path} 读取 {len(df)} 行")
            return df
        except Exception as exc:
            logger.error(f"读取 CSV 失败 {csv_path}: {exc}")
            return pd.DataFrame()
