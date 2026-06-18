"""数据校验器 — Phase 6: 为 10 个指标定义合理范围，自动校验
启动和刷新后自动运行，标记超限数据
"""
from dataclasses import dataclass, field
from datetime import datetime

from loguru import logger

from data.data_service import get_data, get_indicator


@dataclass
class ValidationRule:
    """单个指标校验规则"""
    indicator_id: str
    name: str
    min_value: float
    max_value: float
    description: str


# ── 10 个指标的合理范围定义 ──
_RULES: list[ValidationRule] = [
    ValidationRule("cpi", "居民消费价格指数", -3.0, 10.0, "CPI 同比通常在 ±3% 波动"),
    ValidationRule("ppi", "工业生产者出厂价格指数", -10.0, 15.0, "PPI 同比波动范围较大"),
    ValidationRule("pmi", "制造业采购经理指数", 35.0, 65.0, "PMI 一般在 40-60 之间"),
    ValidationRule("gdp", "国内生产总值", -10.0, 20.0, "GDP 同比通常在 0-15%"),
    ValidationRule("m2", "广义货币供应量", 0.0, 30.0, "M2 同比一般在 5-25%"),
    ValidationRule("retail_sales", "社会消费品零售总额", -30.0, 30.0, "消费数据波动较大"),
    ValidationRule("fai", "固定资产投资", -20.0, 40.0, "固投累计同比范围较宽"),
    ValidationRule("trade", "进出口总额", -500.0, 2000.0, "贸易差额（亿美元）波动范围较大"),
    ValidationRule("iav", "工业增加值", -15.0, 25.0, "工业增加值同比在 ±15%"),
    ValidationRule("unemployment", "城镇调查失业率", 4.0, 8.0, "失业率通常在 4.5-6.5%"),
]


def get_rule(indicator_id: str) -> ValidationRule | None:
    """按 ID 查找校验规则"""
    for r in _RULES:
        if r.indicator_id == indicator_id:
            return r
    return None


def validate(indicator_id: str) -> list[dict]:
    """校验单个指标最新值是否在合理范围内

    Returns:
        问题列表，每个含 indicator_id / value / message
    """
    rule = get_rule(indicator_id)
    if not rule:
        return []

    df = get_data(indicator_id)
    if df.empty:
        return [{"indicator_id": indicator_id, "value": None, "message": "无数据，无法校验"}]

    issues = []
    # 检查最新值
    latest = df["value"].iloc[-1]
    if latest < rule.min_value or latest > rule.max_value:
        issues.append({
            "indicator_id": indicator_id,
            "value": latest,
            "message": f"最新值 {latest:.2f} 超出合理范围 [{rule.min_value}, {rule.max_value}] — {rule.description}",
        })

    # 检查是否有空值
    null_count = df["value"].isna().sum()
    if null_count > 0:
        issues.append({
            "indicator_id": indicator_id,
            "value": None,
            "message": f"数据中存在 {null_count} 个空值",
        })

    if not issues:
        logger.debug(f"校验通过: {indicator_id} = {latest:.2f} (范围 {rule.min_value}~{rule.max_value})")
    return issues


def validate_all() -> list[dict]:
    """校验全部 10 个指标的最新值

    Returns:
        所有问题的汇总列表
    """
    all_issues = []
    for rule in _RULES:
        issues = validate(rule.indicator_id)
        all_issues.extend(issues)

    total = len(_RULES)
    good = total - len(all_issues)
    logger.info(f"全量校验: {good}/{total} 正常")
    return all_issues
