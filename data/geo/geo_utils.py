"""Geo 工具函数 — 加载 GeoJSON / 经济数据 / 坐标提取 / 数据注入 / 贸易弧线"""
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path

import pandas as pd
from loguru import logger

GEO_DIR = Path(__file__).resolve().parent


def load_geojson(name: str) -> dict:
    """加载 GeoJSON 文件"""
    path = GEO_DIR / name
    if not path.exists():
        logger.warning(f"GeoJSON 不存在: {path}")
        return {"type": "FeatureCollection", "features": []}
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_country_geojson() -> dict:
    """加载高清国家边界 GeoJSON（177 国，含 ADMIN/ISO_A3 属性）"""
    return load_geojson("world_countries_admin.json")


def load_gdp_data() -> pd.DataFrame:
    """加载世界 GDP 数据，返回最近一年各国 GDP"""
    path = GEO_DIR / "world_gdp.csv"
    if path.exists():
        df = pd.read_csv(path, encoding="utf-8")
        latest = df["year"].max()
        return df[df["year"] == latest][["country_code", "country_name", "gdp_value"]]
    return pd.DataFrame(columns=["country_code", "country_name", "gdp_value"])


def _haversine(lon1, lat1, lon2, lat2) -> float:
    """两点间球面距离（千米）"""
    R = 6371
    dlon, dlat = radians(lon2 - lon1), radians(lat2 - lat1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return 2 * R * asin(sqrt(a))


def create_trade_arcs(gdp_df: pd.DataFrame, geojson: dict, top_n: int = 10) -> pd.DataFrame:
    """从 GDP 前 top_n 国家生成两两贸易弧线数据"""
    top = gdp_df.sort_values("gdp_value", ascending=False).head(top_n)
    iso2_map = _build_iso2_to_iso3()
    top_codes = set()
    top_names = set()
    top_iso3 = set()
    for _, row in top.iterrows():
        code = str(row.get("country_code", "")).strip()
        name = str(row.get("country_name", "")).strip()
        if code and code != "nan":
            top_codes.add(code.upper())
            iso3 = iso2_map.get(code.upper())
            if iso3:
                top_iso3.add(iso3)
        if name and name != "nan":
            top_names.add(name.upper())

    country_coords = {}
    for feat in geojson.get("features", []):
        props = feat.get("properties", {})
        iso = (props.get("ISO_A3") or props.get("iso_a3") or "").upper()
        admin = props.get("ADMIN") or props.get("admin") or props.get("NAME") or ""
        if iso in top_codes or iso in top_iso3 or admin.upper() in top_names:
            coords = extract_centroid(feat.get("geometry", {}))
            if coords:
                country_coords[iso] = {"lon": coords[0], "lat": coords[1], "name": name}

    arcs = []
    codes = list(country_coords.keys())
    for i in range(len(codes)):
        for j in range(i + 1, len(codes)):
            src, dst = country_coords[codes[i]], country_coords[codes[j]]
            dist_km = _haversine(src["lon"], src["lat"], dst["lon"], dst["lat"])
            height = max(0.1, min(1.0, dist_km / 20000))
            arcs.append({
                "source_lon": src["lon"], "source_lat": src["lat"],
                "target_lon": dst["lon"], "target_lat": dst["lat"],
                "height": height, "source_name": src["name"], "target_name": dst["name"],
            })
    logger.info(f"生成 {len(arcs)} 条贸易弧线（前 {top_n} 大经济体）")
    return pd.DataFrame(arcs)


def _gdp_color(gdp: float) -> list[int]:
    """按 GDP 返回填色 [R,G,B,A]：高 GDP 亮绿，低 GDP 深蓝灰（5 档）"""
    if gdp <= 0:
        return [30, 40, 60, 150]
    b = gdp / 3e13
    if b < 0.02:
        return [20, 40, 70, 180]
    if b < 0.1:
        return [30, 80, 120, 190]
    if b < 0.3:
        return [40, 130, 150, 200]
    if b < 0.6:
        return [20, 180, 160, 210]
    return [0, 212, 170, 220]


def _build_iso2_to_iso3() -> dict[str, str]:
    """iso2 → iso3 国家代码映射"""
    raw = ("AD:AND AE:ARE AF:AFG AG:ATG AI:AIA AL:ALB AM:ARM AO:AGO AR:ARG AS:ASM AT:AUT AU:AUS AW:ABW AZ:AZE "
           "BA:BIH BB:BRB BD:BGD BE:BEL BF:BFA BG:BGR BH:BHR BI:BDI BJ:BEN BM:BMU BN:BRN BO:BOL BR:BRA BS:BHS BT:BTN BW:BWA BY:BLR BZ:BLZ "
           "CA:CAN CC:CCK CD:COD CF:CAF CG:COG CH:CHE CI:CIV CK:COK CL:CHL CM:CMR CN:CHN CO:COL CR:CRI CU:CUB CV:CPV CX:CXR CY:CYP CZ:CZE "
           "DE:DEU DJ:DJI DK:DNM DM:DMA DO:DOM DZ:DZA EC:ECU EE:EST EG:EGY EH:ESH ER:ERI ES:ESP ET:ETH "
           "FI:FIN FJ:FJI FK:FLK FM:FSM FO:FRO FR:FRA GA:GAB GB:GBR GD:GRD GE:GEO GF:GUF GG:GGY GH:GHA GI:GIB GL:GRL GM:GMB GN:GIN GP:GLP "
           "GQ:GNQ GR:GRC GS:SGS GT:GTM GU:GUM GW:GNB GY:GUY HK:HKG HN:HND HR:HRV HT:HTI HU:HUN "
           "ID:IDN IE:IRL IL:ISR IM:IMN IN:IND IO:IOT IQ:IRQ IR:IRN IS:ISL IT:ITA "
           "JE:JEY JM:JAM JO:JOR JP:JPN KE:KEN KG:KGZ KH:KHM KI:KIR KM:COM KN:KNA KP:PRK KR:KOR KW:KWT KY:CYM KZ:KAZ "
           "LA:LAO LB:LBN LC:LCA LI:LIE LK:LKA LR:LBR LS:LSO LT:LTU LU:LUX LV:LVA LY:LBY "
           "MA:MAR MC:MCO MD:MDA ME:MNE MG:MDG MH:MHL MK:MKD ML:MLI MM:MMR MN:MNG MO:MAC MP:MNP MQ:MTQ MR:MRT MS:MSR MT:MLT MU:MUS MV:MDV MW:MWI MX:MEX MY:MYS MZ:MOZ "
           "NA:NAM NC:NCL NE:NER NF:NFK NG:NGA NI:NIC NL:NLD NO:NOR NP:NPL NR:NRU NU:NIU NZ:NZL "
           "OM:OMN PA:PAN PE:PER PF:PYF PG:PNG PH:PHL PK:PAK PL:POL PM:SPN PN:PCN PR:PRI PS:PSE PT:PRT PW:PLW PY:PRY "
           "QA:QAT RO:ROU RS:SRB RU:RUS RW:RWA SA:SAU SB:SLB SC:SYC SD:SDN SE:SWE SG:SGP SH:SHN SI:SVN SK:SVK SL:SLE SM:SMR SN:SEN SO:SOM SR:SUR ST:STP SV:SLV SY:SYR SZ:SWZ "
           "TC:TCA TD:TCD TG:TGO TH:THA TJ:TJK TK:TKL TL:TLS TM:TKM TN:TUN TO:TON TR:TUR TT:TTO TV:TUV TW:TWN TZ:TZA "
           "UA:UKR UG:UGA US:USA UY:URY UZ:UZB VA:VAT VC:VCT VE:VEN VG:VGB VI:VIR VN:VNM VU:VUT "
           "WF:WLF WS:WSM YE:YEM ZA:ZAF ZM:ZMB ZW:ZWE")
    result = {}
    for p in raw.split():
        parts = p.split(":")
        if len(parts) == 2:
            result[parts[0]] = parts[1]
    return result


def enrich_world_geojson(geojson: dict, gdp_df: pd.DataFrame) -> dict:
    """将 GDP 数据注入世界 GeoJSON properties"""
    # iso2 → iso3 映射（世界银行用 2 字母代码，GeoJSON 用 3 字母）
    iso2_to_iso3 = _build_iso2_to_iso3()

    gdp_map = {}
    name_map = {}
    for _, row in gdp_df.iterrows():
        code = str(row["country_code"]).strip() if pd.notna(row.get("country_code")) else ""
        name = str(row["country_name"]).strip()
        val = row["gdp_value"]
        # 尝试 iso2 → iso3 映射
        iso3 = iso2_to_iso3.get(code.upper()) if code else ""
        if iso3:
            gdp_map[iso3] = val
        if code and code != "nan":
            gdp_map[code.upper()] = val
        if name and name != "nan":
            gdp_map[name.upper()] = val

    for feat in geojson.get("features", []):
        props = feat.get("properties", {})
        iso_a3 = (props.get("ISO_A3") or props.get("iso_a3") or "").upper()
        adm0 = (props.get("ADMIN") or props.get("admin") or props.get("NAME") or "").upper()
        gdp = gdp_map.get(iso_a3) or gdp_map.get(adm0) or 0
        props["gdp_value"] = gdp
        log_gdp = max(0, gdp / 1e9)
        props["gdp_height"] = max(0.1, log_gdp ** 0.3 * 2) if gdp > 0 else 0
        props["gdp_label"] = f"${gdp/1e9:.1f}B" if gdp > 0 else "N/A"
        props["gdp_color"] = _gdp_color(gdp)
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
                                  height_scale: float = 200000) -> list[dict]:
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
                "gdp_color": props.get("gdp_color", [0, 212, 170, 220]),
            })
    return centers
