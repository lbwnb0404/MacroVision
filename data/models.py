"""数据时效性模型 — SourceInfo(单指标) + FreshnessSummary(全局汇总)
Phase 6: 数据透明度 × 时效性管理
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class SourceInfo:
    """单个指标的时效性与数据源信息"""
    indicator_id: str
    name: str
    source_label: str
    frequency: str
    expected_day: int
    latest_date: Optional[str] = None
    latest_value: Optional[float] = None
    row_count: int = 0
    cached_at: Optional[str] = None
    status: str = "unknown"  # fresh / stale / pending / error / csv_fallback
    days_since_update: int = -1
    error_message: str = ""


@dataclass
class FreshnessSummary:
    """全局时效性汇总"""
    total: int = 0
    fresh: int = 0
    stale: int = 0
    error: int = 0
    csv_fallback: int = 0
    last_refresh_time: Optional[str] = None
    overall_health: str = "unknown"  # good / fair / poor
    indicators: list[SourceInfo] = field(default_factory=list)

    @property
    def fresh_ratio(self) -> float:
        """新鲜率 = fresh / total"""
        if self.total == 0:
            return 0.0
        return round(self.fresh / self.total * 100, 1)
