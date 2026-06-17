"""3D 地球渲染引擎 — Phase 7: pydeck 全球/中国双模式
模式: global → 3D 地球 + GDP 柱状图 | china → 省份填色 + 经济柱状图
"""
from loguru import logger

from data.geo.geo_utils import (
    enrich_china_geojson,
    enrich_world_geojson,
    extract_centers_from_geojson,
    load_gdp_data,
    load_geojson,
    load_province_data,
)


def create_globe(mode: str = "global") -> str:
    """创建 3D 地图的 pydeck HTML 字符串

    Args:
        mode: "global" 全球模式 | "china" 中国模式

    Returns:
        pydeck Deck 的 HTML 字符串
    """
    try:
        import pydeck as pdk
    except ImportError:
        logger.error("pydeck 未安装")
        return "<p>pydeck 未安装</p>"

    if mode == "global":
        return _render_global(pdk)
    elif mode == "china":
        return _render_china(pdk)
    logger.warning(f"未知模式: {mode}")
    return _render_global(pdk)


def _render_global(pdk) -> str:
    """全球模式: 3D 地球 + 国家边界 + GDP 柱"""
    geojson = load_geojson("world_countries.json")
    gdp_df = load_gdp_data()
    geojson = enrich_world_geojson(geojson, gdp_df)
    centers = extract_centers_from_geojson(geojson, "gdp_height", 500000)

    layers = [
        pdk.Layer("GeoJsonLayer", data=geojson,
            opacity=0.3, stroked=True, filled=False,
            get_line_color=[100, 200, 180, 150], line_width_min_pixels=0.8,
            pickable=True),
        pdk.Layer("ColumnLayer", data=centers,
            get_position=["lon", "lat"], get_elevation="height",
            elevation_scale=1, radius=60000,
            get_fill_color=[0, 212, 170, 220],
            pickable=True, auto_highlight=True, extruded=True),
    ]

    deck = pdk.Deck(layers=layers,
        initial_view_state=pdk.ViewState(latitude=20, longitude=0, zoom=1, pitch=30),
        tooltip={"html": "<b>{name}</b><br/>GDP: {gdp_label}",
                 "style": {"backgroundColor": "#1a1f2e", "color": "#e5e7eb"}},
        map_style=None)
    return deck.to_html(as_string=True)


def _render_china(pdk) -> str:
    """中国模式: 省份填色 + GDP 柱"""
    geojson = load_geojson("china_provinces.json")
    eco_df = load_province_data()
    geojson = enrich_china_geojson(geojson, eco_df)
    centers = extract_centers_from_geojson(geojson, "gdp_height", 50000)

    layers = [
        pdk.Layer("GeoJsonLayer", data=geojson,
            opacity=0.6, stroked=True, filled=True,
            get_fill_color=[30, 60, 90, 200],
            get_line_color=[0, 212, 170, 200], line_width_min_pixels=1.5,
            pickable=True, auto_highlight=True),
        pdk.Layer("ColumnLayer", data=centers,
            get_position=["lon", "lat"], get_elevation="height",
            elevation_scale=1, radius=30000,
            get_fill_color=[0, 212, 170, 250],
            pickable=True, auto_highlight=True, extruded=True),
    ]

    deck = pdk.Deck(layers=layers,
        initial_view_state=pdk.ViewState(latitude=35, longitude=105, zoom=3, pitch=35),
        tooltip={"html": "<b>{name}</b><br/>GDP: {gdp_label}<br/>人口: {pop}万",
                 "style": {"backgroundColor": "#1a1f2e", "color": "#e5e7eb"}},
        map_style=None)
    return deck.to_html(as_string=True)
