"""测试 3D 地理数据模块 — geo 包"""
from pathlib import Path

from data.geo.china_geo import load_province_data
from data.geo.geo_utils import (
    create_trade_arcs,
    enrich_world_geojson,
    extract_centroid,
    load_country_geojson,
    load_gdp_data,
    load_geojson,
)
from data.geo.globe_renderer import create_globe

GEO_DIR = Path(__file__).resolve().parent.parent / "data" / "geo"


class TestGeoJSON:
    """测试 GeoJSON 文件加载"""

    def test_world_geojson_exists(self):
        """世界 GeoJSON 应至少 100 个要素"""
        gj = load_geojson("world_countries.json")
        assert len(gj["features"]) >= 100

    def test_china_geojson_exists(self):
        """中国 GeoJSON 应至少 30 个省份"""
        gj = load_geojson("china_provinces.json")
        assert len(gj["features"]) >= 30

    def test_country_admin_geojson(self):
        """高清国家边界 GeoJSON 应有 177 个要素"""
        gj = load_country_geojson()
        assert len(gj["features"]) >= 170
        # 检查 ADMIN 和 ISO_A3 属性
        props = gj["features"][0].get("properties", {})
        assert "ADMIN" in props or "admin" in props

    def test_extract_centroid_point(self):
        """Point 类型的坐标提取"""
        geom = {"type": "Point", "coordinates": [116.4, 39.9]}
        assert extract_centroid(geom) == [116.4, 39.9]

    def test_extract_centroid_polygon(self):
        """Polygon 类型的坐标提取"""
        geom = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}
        assert extract_centroid(geom) == [0, 0]

    def test_extract_centroid_none(self):
        """空几何返回 None"""
        assert extract_centroid(None) is None
        assert extract_centroid({}) is None


class TestDataLoading:
    """测试经济数据加载"""

    def test_gdp_data_loaded(self):
        """GDP 数据应有记录"""
        df = load_gdp_data()
        assert len(df) > 0
        assert "country_code" in df.columns
        assert "gdp_value" in df.columns

    def test_province_data_loaded(self):
        """省份数据应有记录"""
        df = load_province_data()
        assert len(df) > 0
        assert "province_name" in df.columns


class TestTradeArcs:
    """测试贸易弧线生成"""

    def test_create_trade_arcs(self):
        """前 10 大经济体应生成弧线"""
        geojson = load_country_geojson()
        gdp_df = load_gdp_data()
        arcs = create_trade_arcs(gdp_df, geojson, top_n=10)
        assert len(arcs) > 0
        assert "source_lon" in arcs.columns
        assert "target_lat" in arcs.columns

    def test_enrich_world_geojson(self):
        """GDP 注入应产生 gdp_color 属性"""
        geojson = load_country_geojson()
        gdp_df = load_gdp_data()
        enriched = enrich_world_geojson(geojson, gdp_df)
        props = enriched["features"][0].get("properties", {})
        assert "gdp_color" in props
        assert "gdp_height" in props


class TestGlobeRenderer:
    """测试 pydeck 渲染"""

    def test_global_mode_returns_html(self):
        """全球模式应返回含自动旋转的 HTML 字符串"""
        html = create_globe("global")
        assert isinstance(html, str)
        assert len(html) > 500
        assert "<script>" in html  # 含自动旋转 JS

    def test_china_mode_returns_html(self):
        """中国模式应返回 HTML 字符串"""
        html = create_globe("china")
        assert isinstance(html, str)
        assert len(html) > 500

    def test_unknown_mode_fallback(self):
        """未知模式应回退到 global"""
        html = create_globe("unknown")
        assert isinstance(html, str)
        assert len(html) > 500
