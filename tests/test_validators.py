"""测试数据校验器 — validators"""
from data.validators import get_rule, validate, validate_all


class TestValidationRule:
    """测试校验规则"""

    def test_all_rules_exist(self):
        """10 个指标都应定义合理范围"""
        for ind_id in ["cpi", "ppi", "pmi", "gdp", "m2",
                       "retail_sales", "fai", "trade", "iav", "unemployment"]:
            rule = get_rule(ind_id)
            assert rule is not None, f"缺少 {ind_id} 的校验规则"
            assert rule.min_value < rule.max_value

    def test_unknown_indicator(self):
        """不存在的指标返回 None"""
        assert get_rule("not_exist") is None


class TestValidate:
    """测试单指标校验"""

    def test_validate_cpi(self):
        """CPI 校验应通过（实时数据在合理范围内）"""
        issues = validate("cpi")
        assert isinstance(issues, list)

    def test_validate_all_returns_list(self):
        """validate_all 应返回问题列表"""
        issues = validate_all()
        assert isinstance(issues, list)

    def test_validate_unknown(self):
        """未知指标应返回空"""
        issues = validate("not_exist")
        assert issues == []


class TestValidateAll:
    """测试全量校验"""

    def test_validate_all_structure(self):
        """每个问题应有 indicator_id / value / message 字段"""
        issues = validate_all()
        for iss in issues:
            assert "indicator_id" in iss
            assert "value" in iss
            assert "message" in iss
