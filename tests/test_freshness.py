"""测试数据时效性管理 — freshness + models"""
from data.freshness import get_freshness_summary, get_last_refresh_time, get_source_info, refresh_all
from data.models import FreshnessSummary, SourceInfo


class TestSourceInfo:
    """测试 SourceInfo 数据类"""

    def test_default_values(self):
        """默认值应正确初始化"""
        info = SourceInfo(indicator_id="test", name="测试", source_label="来源", frequency="monthly", expected_day=10)
        assert info.indicator_id == "test"
        assert info.status == "unknown"
        assert info.days_since_update == -1

    def test_real_indicator_cpi(self):
        """获取 CPI 的时效性信息应返回有效数据"""
        info = get_source_info("cpi")
        assert info.indicator_id == "cpi"
        assert info.name == "居民消费价格指数"
        assert info.source_label == "国家统计局"
        assert info.expected_day == 9
        assert info.row_count > 0

    def test_unknown_indicator(self):
        """不存在的指标返回空 SourceInfo"""
        info = get_source_info("not_exist")
        assert info.name == "未知"
        assert info.status == "unknown"


class TestFreshnessSummary:
    """测试 FreshnessSummary 数据类"""

    def test_default_summary(self):
        """默认汇总应正确初始化"""
        summary = FreshnessSummary()
        assert summary.total == 0
        assert summary.fresh_ratio == 0.0
        assert summary.overall_health == "unknown"

    def test_fresh_ratio_calculation(self):
        """fresh_ratio = fresh / total """
        summary = FreshnessSummary(total=10, fresh=7)
        assert summary.fresh_ratio == 70.0

    def test_get_freshness_summary(self):
        """全局汇总应返回 10 个指标的信息"""
        summary = get_freshness_summary()
        assert summary.total == 10
        assert len(summary.indicators) == 10
        # 至少有一些指标是 fresh 或有效状态
        assert summary.fresh + summary.csv_fallback + summary.stale > 0

    def test_get_last_refresh_time(self):
        """未刷新时返回 None"""
        assert get_last_refresh_time() is None


class TestRefreshAll:
    """测试并行刷新"""

    def test_refresh_all_returns_summary(self):
        """refresh_all 应返回 FreshnessSummary"""
        summary = refresh_all()
        assert isinstance(summary, FreshnessSummary)
        assert summary.total == 10
        # 至少成功获取部分指标
        assert summary.fresh + summary.csv_fallback > 0

    def test_refresh_all_updates_timestamp(self):
        """刷新后应更新最近刷新时间"""
        refresh_all()
        ts = get_last_refresh_time()
        assert ts is not None
        assert "T" in ts  # ISO 格式
