"""阈值告警 — 加载阈值配置 + 检查指标值 + 活跃告警列表"""
from pathlib import Path

import yaml
from loguru import logger

from data.data_service import get_data, get_indicator, load_indicators

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"
THRESHOLD_PATH = CONFIG_DIR / "thresholds.yaml"


def load_thresholds() -> dict:
    """读取阈值配置"""
    if not THRESHOLD_PATH.exists():
        logger.warning(f"阈值文件不存在: {THRESHOLD_PATH}")
        return {}
    try:
        with open(THRESHOLD_PATH, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        logger.debug(f"加载 {len(data.get('thresholds', {}))} 个阈值配置")
        return data.get("thresholds", {})
    except Exception as exc:
        logger.error(f"加载阈值配置失败: {exc}")
        return {}


def check_threshold(indicator_id: str, value: float) -> dict | None:
    """检查单个指标值是否触发告警

    Returns:
        {indicator_id, name, value, level, message} 或 None
    """
    thresholds = load_thresholds()
    rule = thresholds.get(indicator_id)
    if not rule:
        return None
    label = rule.get("label", "")
    alerts = []
    upper = rule.get("upper")
    lower = rule.get("lower")
    if upper is not None and value > upper:
        return {"indicator_id": indicator_id, "value": value,
                "level": "danger", "message": f"{label}: {value:.1f} > 阈值 {upper}"}
    if lower is not None and value < lower:
        return {"indicator_id": indicator_id, "value": value,
                "level": "warning", "message": f"{label}: {value:.1f} < 阈值 {lower}"}
    return None


def get_active_alerts() -> list[dict]:
    """检查所有指标最新值，返回活跃告警列表"""
    alerts = []
    thresholds = load_thresholds()
    for ind_id in thresholds:
        df = get_data(ind_id)
        if df.empty:
            continue
        val = df["value"].iloc[-1]
        alert = check_threshold(ind_id, val)
        if alert:
            ind = get_indicator(ind_id)
            alert["name"] = ind["name"] if ind else ind_id
            alerts.append(alert)
    if alerts:
        logger.warning(f"发现 {len(alerts)} 个活跃告警")
    return alerts
