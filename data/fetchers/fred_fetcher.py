"""FRED API 数据获取器 — Phase 5 美国经济对比数据
需要 .env 文件中的 FRED_API_KEY 配置
"""
from pathlib import Path

import pandas as pd
from loguru import logger

from data.fetchers.base_fetcher import BaseFetcher

# FRED 系列 ID → 我们的指标 ID 映射
FRED_SERIES_MAP = {
    "cpi": "CPIAUCSL",
    "ppi": "PPIACO",
    "pmi": "NAPM",
    "gdp": "GDPC1",
    "m2": "M2SL",
    "unemployment": "UNRATE",
    "retail_sales": "RSXFS",
}


class FREDFetcher(BaseFetcher):
    """从 FRED API 获取美国经济指标对比数据"""

    def fetch_raw(self, indicator_id: str, **kwargs) -> pd.DataFrame:
        """通过 FRED API 获取指定指标的美国对比数据"""
        from dotenv import load_dotenv
        import os

        # 加载 .env（如存在）
        env_path = Path(__file__).resolve().parent.parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)

        api_key = os.getenv("FRED_API_KEY")
        if not api_key:
            logger.warning("FRED_API_KEY 未配置，跳过 FRED 数据获取（创建 .env 文件设置）")
            return pd.DataFrame()

        series_id = FRED_SERIES_MAP.get(indicator_id)
        if not series_id:
            logger.debug(f"指标 {indicator_id} 无 FRED 映射")
            return pd.DataFrame()

        try:
            from fredapi import Fred
            fred = Fred(api_key=api_key)
            series = fred.get_series(series_id)
            if series.empty:
                logger.warning(f"FRED 系列 {series_id} 返回空")
                return pd.DataFrame()

            result = series.reset_index()
            result.columns = ["date", "value"]
            logger.info(f"FRED {series_id} → 指标 {indicator_id}: {len(result)} 行")
            return result

        except ImportError:
            logger.error("fredapi 未安装，请 pip install fredapi")
            return pd.DataFrame()
        except Exception as exc:
            logger.error(f"FRED 获取 {indicator_id}({series_id}) 失败: {exc}")
            return pd.DataFrame()
