"""数据获取器抽象基类
所有数据源（CSV / AKShare / Fred）统一继承此接口
"""
from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd
from loguru import logger


class BaseFetcher(ABC):
    """数据获取器基类 — 子类必须实现 fetch_raw"""

    def __init__(self, data_dir: str | Path = "data/csv"):
        self.data_dir = Path(data_dir)

    # ── 公开接口 ──

    def fetch(self, indicator_id: str, **kwargs) -> pd.DataFrame:
        """获取指定指标的 DataFrame（列: date, value），失败返回空表"""
        try:
            df = self.fetch_raw(indicator_id, **kwargs)
            if df.empty:
                logger.warning(f"指标 {indicator_id} 返回空数据")
                return pd.DataFrame(columns=["date", "value"])
            df = self._normalize(df, indicator_id)
            logger.info(f"指标 {indicator_id} ─ 获取 {len(df)} 条数据")
            return df
        except Exception as exc:
            logger.error(f"获取指标 {indicator_id} 失败: {exc}")
            return pd.DataFrame(columns=["date", "value"])

    # ── 子类实现 ──

    @abstractmethod
    def fetch_raw(self, indicator_id: str, **kwargs) -> pd.DataFrame:
        """子类实现：从具体数据源读取原始 DataFrame"""

    # ── 内部方法 ──

    @staticmethod
    def _normalize(df: pd.DataFrame, indicator_id: str) -> pd.DataFrame:
        """统一为 (date, value) 两列标准格式，date 列转为 datetime"""
        if df.empty:
            return df
        # 尝试自动识别日期列
        date_cols = [c for c in df.columns if "date" in c.lower()]
        val_cols = [c for c in df.columns if "value" in c.lower()]
        if date_cols and val_cols:
            df = df.rename(columns={date_cols[0]: "date", val_cols[0]: "value"})
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        df = df.dropna(subset=["date", "value"]).sort_values("date").reset_index(drop=True)
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df = df.dropna(subset=["value"])
        # 全量去重：同一天只保留一行（取均值）
        dups = df["date"].duplicated(keep=False).sum()
        if dups > 0:
            df = df.groupby("date", as_index=False)["value"].mean()
        return df[["date", "value"]]
