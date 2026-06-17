"""中国省份地理工具 — 省份映射 + 省份 GDP 填色 + 数据注入"""
import json
from pathlib import Path

import pandas as pd
from loguru import logger

from data.geo.geo_utils import GEO_DIR

# ── 省名称标准化映射 ──
_PROVINCE_NAME_MAP = {
    "北京市": "北京市", "天津市": "天津市", "上海市": "上海市", "重庆市": "重庆市",
    "河北省": "河北省", "山西省": "山西省", "辽宁省": "辽宁省", "吉林省": "吉林省",
    "黑龙江省": "黑龙江省", "江苏省": "江苏省", "浙江省": "浙江省", "安徽省": "安徽省",
    "福建省": "福建省", "江西省": "江西省", "山东省": "山东省", "河南省": "河南省",
    "湖北省": "湖北省", "湖南省": "湖南省", "广东省": "广东省", "海南省": "海南省",
    "四川省": "四川省", "贵州省": "贵州省", "云南省": "云南省", "陕西省": "陕西省",
    "甘肃省": "甘肃省", "青海省": "青海省", "台湾省": "台湾省",
    "内蒙古自治区": "内蒙古区", "广西壮族自治区": "广西区",
    "西藏自治区": "西藏区", "宁夏回族自治区": "宁夏区",
    "新疆维吾尔自治区": "新疆区",
    "香港特别行政区": "香港", "澳门特别行政区": "澳门",
}

_PROVINCE_TO_CODE = {
    "北京市": "BJ", "天津市": "TJ", "上海市": "SH", "重庆市": "CQ",
    "河北省": "HEB", "山西省": "SX", "辽宁省": "LN", "吉林省": "JL",
    "黑龙江省": "HLJ", "江苏省": "JS", "浙江省": "ZJ", "安徽省": "AH",
    "福建省": "FJ", "江西省": "JX", "山东省": "SD", "河南省": "HEN",
    "湖北省": "HUB", "湖南省": "HUN", "广东省": "GD", "海南省": "HAIN",
    "四川省": "SC", "贵州省": "GZ", "云南省": "YN", "陕西省": "SX2",
    "甘肃省": "GS", "青海省": "QH", "台湾省": "TWN",
    "内蒙古自治区": "NMG", "广西壮族自治区": "GX",
    "西藏自治区": "XZ", "宁夏回族自治区": "NX",
    "新疆维吾尔自治区": "XJ",
    "香港特别行政区": "HK", "澳门特别行政区": "MC",
}


def load_province_data() -> pd.DataFrame:
    """加载省份经济数据"""
    path = GEO_DIR / "china_province_data.csv"
    if path.exists():
        return pd.read_csv(path, encoding="utf-8")
    return pd.DataFrame(columns=["province_code", "province_name", "gdp_2023", "gdp_2022", "pop_2023"])


def _gdp_color(gdp: float) -> list[int]:
    """省份 GDP 填色（5 档，单位亿元）"""
    if gdp <= 0:
        return [30, 40, 60, 150]
    if gdp < 5000:
        return [30, 60, 90, 180]
    if gdp < 20000:
        return [30, 100, 130, 190]
    if gdp < 50000:
        return [20, 150, 150, 200]
    if gdp < 100000:
        return [10, 190, 170, 220]
    return [0, 212, 170, 240]


def enrich_china_geojson(geojson: dict, eco_df: pd.DataFrame) -> dict:
    """将省份经济数据注入中国 GeoJSON"""
    eco_map = {}
    for _, row in eco_df.iterrows():
        eco_map[str(row["province_name"]).strip()] = {
            "gdp_2023": row.get("gdp_2023", 0),
            "gdp_2022": row.get("gdp_2022", 0),
            "pop_2023": row.get("pop_2023", 0),
        }
    for feat in geojson.get("features", []):
        props = feat.get("properties", {})
        name = props.get("name", "")
        mapped = _PROVINCE_NAME_MAP.get(name, name)
        eco = eco_map.get(mapped, {})
        gdp = eco.get("gdp_2023", 0)
        props["gdp_2023"] = gdp
        props["gdp_height"] = max(0.1, gdp / 1000) if gdp > 0 else 0
        props["pop_2023"] = eco.get("pop_2023", 0)
        props["gdp_label"] = f"{gdp:.0f}亿" if gdp > 0 else "N/A"
        props["province_code"] = _PROVINCE_TO_CODE.get(name, "")
        props["gdp_color"] = _gdp_color(gdp)
    return geojson
