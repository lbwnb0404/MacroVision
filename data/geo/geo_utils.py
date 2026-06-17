"""Geo 工具函数 — 加载 GeoJSON / 经济数据 / 坐标提取 / 数据注入"""
import json
from pathlib import Path

import pandas as pd
from loguru import logger

GEO_DIR = Path(__file__).resolve().parent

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


def load_geojson(name: str) -> dict:
    """加载 GeoJSON 文件"""
    path = GEO_DIR / name
    if not path.exists():
        logger.warning(f"GeoJSON 不存在: {path}")
        return {"type": "FeatureCollection", "features": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_gdp_data() -> pd.DataFrame:
    """加载世界 GDP 数据，返回最近一年各国 GDP"""
    path = GEO_DIR / "world_gdp.csv"
    if path.exists():
        df = pd.read_csv(path, encoding="utf-8")
        latest = df["year"].max()
        return df[df["year"] == latest][["country_code", "country_name", "gdp_value"]]
    return pd.DataFrame(columns=["country_code", "country_name", "gdp_value"])


def load_province_data() -> pd.DataFrame:
    """加载省份经济数据"""
    path = GEO_DIR / "china_province_data.csv"
    if path.exists():
        return pd.read_csv(path, encoding="utf-8")
    return pd.DataFrame(columns=["province_code", "province_name", "gdp_2023", "gdp_2022", "pop_2023"])


def enrich_world_geojson(geojson: dict, gdp_df: pd.DataFrame) -> dict:
    """将 GDP 数据注入世界 GeoJSON properties"""
    gdp_map = {}
    for _, row in gdp_df.iterrows():
        code = str(row["country_code"]).upper()
        gdp_map[code] = row["gdp_value"]
        gdp_map[str(row["country_name"]).upper()] = row["gdp_value"]

    for feat in geojson.get("features", []):
        props = feat.get("properties", {})
        iso_a3 = (props.get("ISO_A3") or props.get("iso_a3") or "").upper()
        adm0 = (props.get("ADMIN") or props.get("admin") or props.get("NAME") or "").upper()
        gdp = gdp_map.get(iso_a3) or gdp_map.get(adm0) or 0
        props["gdp_value"] = gdp
        props["gdp_height"] = max(0.1, (gdp / 1e9) ** 0.4) if gdp > 0 else 0
        props["gdp_label"] = f"${gdp/1e9:.1f}B" if gdp > 0 else "N/A"
    return geojson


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
    return geojson


def extract_centroid(geom: dict) -> list | None:
    """从 GeoJSON 几何中提取中心点 [lon, lat]"""
    if not geom:
        return None
    typ = geom.get("type", "")
    coords = geom.get("coordinates", [])
    if typ == "Point":
        return coords[:2]
    if typ in ("MultiPoint", "LineString"):
        return coords[0][:2] if coords else None
    if typ == "Polygon":
        return coords[0][0][:2] if coords and coords[0] else None
    if typ == "MultiPolygon":
        if coords and coords[0] and coords[0][0]:
            return coords[0][0][0][:2]
    return None


def extract_centers_from_geojson(geojson: dict, height_key: str = "gdp_height",
                                  height_scale: float = 500000) -> list[dict]:
    """从 GeoJSON 提取每个要素的中心点 + 高度数据"""
    centers = []
    for feat in geojson.get("features", []):
        props = feat.get("properties", {})
        h = props.get(height_key, 0)
        if h <= 0:
            continue
        coords = extract_centroid(feat.get("geometry", {}))
        if coords:
            centers.append({
                "lat": coords[1], "lon": coords[0],
                "height": h * height_scale,
                "name": props.get("ADMIN") or props.get("admin") or props.get("NAME") or props.get("name", ""),
                "gdp_label": props.get("gdp_label", ""),
                "pop": props.get("pop_2023", 0),
            })
    return centers
