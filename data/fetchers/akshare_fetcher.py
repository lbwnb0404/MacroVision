"""AKShare 实时数据获取器 — Phase 5 中国宏观数据
自动根据 indicators.yaml 中的 live 配置调用对应 AKShare 函数
支持中文日期格式（如"2026年05月份"→ 2026-05-01）
"""
import re
from pathlib import Path

import pandas as pd
from loguru import logger

from data.fetchers.base_fetcher import BaseFetcher


def _parse_cn_date(date_str: str) -> pd.Timestamp | pd.NaT:
    """中文日期 → Timestamp：2026年05月份 → 2026-05-01"""
    try:
        s = str(date_str).strip()
        if re.match(r"^\d{4}-\d{2}", s):
            return pd.to_datetime(s)
        m = re.search(r"(\d{4})年(\d{1,2})月", s)
        if m:
            return pd.Timestamp(year=int(m.group(1)), month=int(m.group(2)), day=1)
        m = re.search(r"(\d{4})年.*?(\d{1,2})", s)
        if m:
            q = int(m.group(2))
            return pd.Timestamp(year=int(m.group(1)), month=min(12, max(1, q)), day=1)
        return pd.to_datetime(s, errors="coerce")
    except Exception:
        return pd.NaT


class AKShareFetcher(BaseFetcher):
    """从 AKShare 实时接口获取中国经济指标数据"""

    def fetch_raw(self, indicator_id: str, **kwargs) -> pd.DataFrame:
        """根据 YAML 配置调用 AKShare 函数"""
        from data.data_service import get_indicator

        ind = get_indicator(indicator_id)
        if not ind:
            return pd.DataFrame()

        live = ind.get("live", {})
        if live.get("source") != "akshare":
            return pd.DataFrame()

        func_name = live.get("func")
        col_value = live.get("col_value", "数值")
        if not func_name:
            logger.warning(f"指标 {indicator_id} 未指定 AKShare 函数")
            return pd.DataFrame()

        try:
            import akshare as ak
            func = getattr(ak, func_name, None)
            if func is None:
                logger.warning(f"AKShare 函数不存在: {func_name}")
                return pd.DataFrame()

            raw = func()
            if raw is None or raw.empty:
                logger.warning(f"AKShare {func_name} 返回空数据")
                return pd.DataFrame()

            # 自动识别日期列
            date_col = None
            for col in raw.columns:
                col_str = str(col)
                if any(k in col_str for k in ["日期", "月份", "时间", "月", "季度", "TRADE_DATE"]):
                    date_col = col
                    break
            if not date_col:
                # 尝试找第一个 datetime 类型列
                for col in raw.columns:
                    if raw[col].dtype.kind == "M":  # datetime64
                        date_col = col
                        break
            if not date_col:
                date_col = raw.columns[1] if len(raw.columns) > 1 else raw.columns[0]

            # 获取数值列
            value_col = None
            for col in raw.columns:
                col_str = str(col)
                # 精确匹配 col_value 或 col_value 是列的子串
                if col_value and col_value in col_str:
                    value_col = col
                    break
            if not value_col:
                # 按关键词匹配
                for col in raw.columns:
                    col_str = str(col)
                    if any(k in col_str for k in ["数值", "值", "指数", "同比增长", "LPR", "美元"]):
                        value_col = col
                        break
            if not value_col:
                value_col = raw.columns[2] if len(raw.columns) > 2 else raw.columns[-1]

            result = raw[[date_col, value_col]].copy()
            result.columns = ["date", "value"]
            result["date"] = result["date"].apply(_parse_cn_date)
            result["value"] = pd.to_numeric(result["value"], errors="coerce")
            result = result.dropna(subset=["date", "value"]).sort_values("date")
            # 去重：同一天只保留一行（取均值）
            dups = result["date"].duplicated(keep=False).sum()
            if dups > 0:
                result = result.groupby("date", as_index=False)["value"].mean()
                logger.info(f"AKShare {func_name} → {indicator_id}: 去重 {dups} 行，剩余 {len(result)} 行")
            logger.info(f"AKShare {func_name} → {indicator_id}: {len(result)} 行")
            return result

        except ImportError:
            logger.error("AKShare 未安装，请 pip install akshare")
            return pd.DataFrame()
        except Exception as exc:
            logger.error(f"AKShare 获取 {indicator_id}({func_name}) 失败: {exc}")
            return pd.DataFrame()
