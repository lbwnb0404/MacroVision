"""世界银行 GDP 数据获取器 — Phase 7
从世界银行 API 获取近 5 年各国 GDP（现价美元），
API 连不上时使用内置示例数据回退
"""
import csv
import io
import json
import urllib.request
from pathlib import Path

import pandas as pd
from loguru import logger

GEO_DIR = Path(__file__).resolve().parent
CSV_PATH = GEO_DIR / "world_gdp.csv"

# ── 内置示例 GDP 数据（前 30 大经济体，单位: 现价美元）──
_FALLBACK_DATA = """country_code,country_name,2020,2021,2022,2023,2024
USA,United States,21433225,23315081,25744110,27360935,28781083
CHN,China,14722731,17881984,17963171,17701397,18400000
JPN,Japan,5047518,5024465,4232078,4214245,4100000
DEU,Germany,3845636,4259944,4071226,4443745,4590000
GBR,United Kingdom,2714453,3137160,3078572,3336962,3490000
IND,India,2671151,3150306,3359011,3554718,3900000
FRA,France,2630293,2958042,2776631,3033568,3130000
ITA,Italy,1887288,2112788,2019643,2249181,2330000
CAN,Canada,1644206,1991687,2137932,2140035,2220000
BRA,Brazil,1445257,1648565,1923724,2174023,2270000
RUS,Russia,1499525,1839616,2270580,2022182,2050000
KOR,Korea,1643852,1810936,1827154,1712891,1760000
AUS,Australia,1328148,1558889,1692701,1723573,1790000
MEX,Mexico,1088732,1314274,1466322,1789000,1860000
ESP,Spain,1283240,1427135,1416009,1582195,1650000
IDN,Indonesia,1059107,1186205,1319000,1371127,1440000
NLD,Netherlands,912876,1008850,1009000,1118372,1160000
SAU,Saudi Arabia,702667,868585,1108149,1067136,1110000
TUR,Turkey,717080,798475,904103,1113349,1180000
CHE,Switzerland,747237,812032,815933,885071,930000
POL,Poland,599621,679571,684383,811229,850000
TWN,Taiwan,669223,773350,760674,755672,790000
ARG,Argentina,385395,486584,630645,649643,680000
SWE,Sweden,538380,626813,580306,593288,620000
IRL,Ireland,426758,503191,523341,533917,560000
NOR,Norway,364791,485323,575241,485415,510000
ISR,Israel,411577,501467,523531,509258,530000
BEL,Belgium,521797,599878,579005,632217,660000
THA,Thailand,501742,505948,495112,512193,530000
ARE,UAE,421254,467291,503598,504172,530000
"""


def fetch_world_gdp(refresh: bool = False) -> pd.DataFrame:
    """获取近 5 年各国 GDP 数据，优先世界银行 API，失败回退内置示例

    Returns:
        DataFrame 列: country_code, country_name, year, gdp_value
    """
    if not refresh and CSV_PATH.exists():
        logger.info(f"GDP 数据已存在: {CSV_PATH}")
        return pd.read_csv(CSV_PATH, encoding="utf-8")

    logger.info("尝试从世界银行 API 获取 GDP 数据...")
    df = _fetch_from_world_bank()
    if not df.empty:
        _save_csv(df)
        return df

    logger.warning("世界银行 API 不可用，使用内置示例数据")
    df = _load_fallback()
    _save_csv(df)
    return df


def _fetch_from_world_bank() -> pd.DataFrame:
    """从世界银行 API 获取 GDP 数据"""
    try:
        url = "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.CD?format=json&per_page=5000&date=2020:2024"
        req = urllib.request.Request(url, headers={"User-Agent": "MacroVision/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = json.load(resp)
        if len(raw) < 2:
            return pd.DataFrame()

        records = []
        for entry in raw[1]:
            if entry.get("value") is None:
                continue
            country = entry.get("country", {})
            cid = country.get("id", "") or ""
            # 用内置 ISO2→ISO3 映射判断是否为国家：能映射的就是国家
            from data.geo.geo_utils import _build_iso2_to_iso3
            iso2_map = _build_iso2_to_iso3()
            if not cid or len(cid) != 2 or not cid.isalpha() or cid.upper() not in iso2_map:
                continue
            records.append({
                "country_code": cid,
                "country_name": country.get("value", ""),
                "year": int(entry["date"]),
                "gdp_value": float(entry["value"]),
            })

        df = pd.DataFrame(records)
        logger.info(f"世界银行 API: 获取 {len(df)} 条 GDP 记录")
        return df

    except Exception as exc:
        logger.warning(f"世界银行 API 请求失败: {exc}")
        return pd.DataFrame()


def _load_fallback() -> pd.DataFrame:
    """加载内置示例 GDP 数据"""
    records = []
    reader = csv.DictReader(io.StringIO(_FALLBACK_DATA))
    for row in reader:
        code = row["country_code"]
        name = row["country_name"]
        for year_str in ["2020", "2021", "2022", "2023", "2024"]:
            val = row.get(year_str, "").strip()
            if val:
                records.append({
                    "country_code": code,
                    "country_name": name,
                    "year": int(year_str),
                    "gdp_value": float(val) * 1e6,  # 表中是百万美元，转美元
                })
    df = pd.DataFrame(records)
    logger.info(f"内置示例数据: {len(df)} 条 GDP 记录, {df['country_code'].nunique()} 个国家")
    return df


def _save_csv(df: pd.DataFrame):
    """保存 GDP 数据到 CSV"""
    CSV_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8")
    logger.info(f"GDP 数据已保存: {CSV_PATH}")


if __name__ == "__main__":
    df = fetch_world_gdp(refresh=True)
    print(df.head())
