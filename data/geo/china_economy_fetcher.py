"""中国各省份经济数据获取器 — Phase 7
从 AKShare 获取各省份 GDP / CPI 等经济指标数据
API 不可用时使用内置示例数据回退
"""
import csv
import io
from pathlib import Path

import pandas as pd
from loguru import logger

GEO_DIR = Path(__file__).resolve().parent
CSV_PATH = GEO_DIR / "china_province_data.csv"

# ── 内置示例数据（31 省份 + 全国，GDP 单位: 亿元）──
_FALLBACK_DATA = """province_code,province_name,gdp_2023,gdp_2022,pop_2023
CN,全国,1260582,1210207,140967
BJ,北京市,43760,41610,2188
SH,上海市,47218,44653,2475
GD,广东省,135673,129119,12684
JS,江苏省,128222,122876,8515
ZJ,浙江省,82553,77715,6577
SD,山东省,92069,87435,10123
HN,河南省,61345,61345,9872
SC,四川省,60135,56750,8374
HB,湖北省,55803,53735,5844
FJ,福建省,54355,53110,4188
HUN,湖南省,50012,48670,6604
AH,安徽省,47071,45045,6127
LN,辽宁省,30209,28975,4182
SX,陕西省,33786,32773,3956
JX,江西省,32200,32075,4528
CQ,重庆市,30146,29129,3213
YN,云南省,30021,28954,4720
GX,广西区,27202,26301,5047
NX,宁夏区,5314,5069,725
NMG,内蒙古区,24627,23159,2396
XJ,新疆区,19126,17741,2585
GS,甘肃省,11863,11202,2492
GZ,贵州省,20913,20165,3852
JX2,江西省,32200,32075,4528
HLJ,黑龙江省,15884,15901,3076
JL,吉林省,13531,13071,2375
NX2,宁夏区,5314,5069,725
QH,青海省,3799,3610,592
XZ,西藏区,2393,2165,365
HAIN,海南省,7551,6818,1027
TWN,台湾省,53274,51247,2342
"""


def fetch_china_province_data(refresh: bool = False) -> pd.DataFrame:
    """获取中国各省份经济数据，优先 AKShare，失败回退内置示例

    Returns:
        DataFrame 列: province_code, province_name, gdp_2023, gdp_2022, pop_2023
    """
    if not refresh and CSV_PATH.exists():
        logger.info(f"省份数据已存在: {CSV_PATH}")
        return pd.read_csv(CSV_PATH, encoding="utf-8")

    logger.info("尝试从 AKShare 获取省份经济数据...")
    df = _fetch_from_akshare()
    if not df.empty:
        _save_csv(df)
        return df

    logger.warning("AKShare 省份数据不可用，使用内置示例")
    df = _load_fallback()
    _save_csv(df)
    return df


def _fetch_from_akshare() -> pd.DataFrame:
    """从 AKShare 获取各省份 GDP 数据"""
    try:
        import akshare as ak
        raw = ak.province_gdp()
        if raw.empty:
            return pd.DataFrame()
        # AKShare province_gdp 返回的列不确定，尝试标准化
        logger.info(f"AKShare province_gdp: {len(raw)} 行, 列: {list(raw.columns)}")
        # 尝试转换为标准格式
        records = []
        for _, row in raw.iterrows():
            records.append({
                "province_code": row.get("省份代码", row.get("地区代码", "")),
                "province_name": row.get("省份", row.get("地区", "")),
                "gdp_2023": row.get("2023年", row.get("2023", 0)),
                "gdp_2022": row.get("2022年", row.get("2022", 0)),
                "pop_2023": 0,
            })
        return pd.DataFrame(records) if records else pd.DataFrame()
    except Exception as exc:
        logger.warning(f"AKShare 省份数据获取失败: {exc}")
        return pd.DataFrame()


def _load_fallback() -> pd.DataFrame:
    """加载内置示例省份数据"""
    df = pd.read_csv(io.StringIO(_FALLBACK_DATA))
    logger.info(f"内置省份数据: {len(df)} 行")
    return df


def _save_csv(df: pd.DataFrame):
    """保存省份数据到 CSV"""
    CSV_PATH.parent.mkdir(exist_ok=True)
    df.to_csv(CSV_PATH, index=False, encoding="utf-8")
    logger.info(f"省份数据已保存: {CSV_PATH}")


if __name__ == "__main__":
    df = fetch_china_province_data(refresh=True)
    print(df.head(10))
