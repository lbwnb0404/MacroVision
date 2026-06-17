"""3D 地球渲染引擎 — Phase 7 大修: GDP 分级填色 + ArcLayer + 自动旋转 + China 优化"""
from loguru import logger

from data.geo.china_geo import enrich_china_geojson, load_province_data
from data.geo.geo_utils import (
    create_trade_arcs,
    enrich_world_geojson,
    extract_centers_from_geojson,
    load_country_geojson,
    load_gdp_data,
    load_geojson,
)


def create_globe(mode: str = "global") -> str:
    """创建 3D 地图的 pydeck HTML（global/china 双模式）"""
    try:
        import pydeck as pdk
    except ImportError:
        logger.error("pydeck 未安装")
        return "<p>pydeck 未安装</p>"
    if mode == "global":
        return _render_global(pdk)
    elif mode == "china":
        return _render_china(pdk)
    return _render_global(pdk)


def _inject_auto_rotate(html: str) -> str:
    """注入 JS 自动旋转脚本，每 50ms longitude +0.005"""
    script = """
<script>
(function(){
var el, check = setInterval(function(){
el = document.querySelector('deckgl-map') || document.querySelector('.deck-container');
if(el&&el.__deck__){clearInterval(check);
var vs = el.__deck__.viewState;
var key = Object.keys(vs)[0];
setInterval(function(){if(vs[key]){vs[key].longitude=(vs[key].longitude+0.005)%360;
el.__deck__.setProps({initialViewState:{...vs[key]}});}},50);
}},200);
})();
</script>"""
    return html.replace("</body>", script + "</body>") if "</body>" in html else html + script


def _render_global(pdk) -> str:
    """全球模式: 国家填色(GDP分级) + 柱状图(对数缩放) + 贸易弧线 + 自动旋转"""
    geojson = load_country_geojson()
    gdp_df = load_gdp_data()
    geojson = enrich_world_geojson(geojson, gdp_df)
    centers = extract_centers_from_geojson(geojson, "gdp_height", 200000)
    arcs_df = create_trade_arcs(gdp_df, geojson, top_n=10)

    layers = [
        pdk.Layer("GeoJsonLayer", data=geojson,
            opacity=0.7, stroked=True, filled=True,
            get_fill_color="properties.gdp_color",
            get_line_color=[100, 200, 180, 120], line_width_min_pixels=0.5,
            pickable=True, auto_highlight=True),
        pdk.Layer("ColumnLayer", data=centers,
            get_position=["lon", "lat"], get_elevation="height",
            elevation_scale=1, radius=50000,
            get_fill_color="gdp_color",
            pickable=True, auto_highlight=True, extruded=True),
        pdk.Layer("ArcLayer", data=arcs_df.to_dict("records"),
            get_source_position=["source_lon", "source_lat"],
            get_target_position=["target_lon", "target_lat"],
            get_source_color=[0, 212, 170, 60],
            get_target_color=[0, 212, 170, 30],
            get_height="height",
            width_scale=1, width_min_pixels=1, width_max_pixels=3,
            pickable=True, auto_highlight=True),
    ]

    deck = pdk.Deck(layers=layers,
        initial_view_state=pdk.ViewState(latitude=20, longitude=0, zoom=1, pitch=35),
        tooltip={"html": "<b>{name}</b><br/>GDP: {gdp_label}",
                 "style": {"backgroundColor": "#1a1f2e", "color": "#e5e7eb"}},
        map_style=None)
    return _inject_auto_rotate(deck.to_html(as_string=True))


def _render_china(pdk) -> str:
    """中国模式: 省份填色(5档GDP) + 柱状图(缩小) + 居中微调"""
    geojson = load_geojson("china_provinces.json")
    eco_df = load_province_data()
    geojson = enrich_china_geojson(geojson, eco_df)
    centers = extract_centers_from_geojson(geojson, "gdp_height", 50000)

    layers = [
        pdk.Layer("GeoJsonLayer", data=geojson,
            opacity=0.7, stroked=True, filled=True,
            get_fill_color="properties.gdp_color",
            get_line_color=[0, 212, 170, 200], line_width_min_pixels=1.5,
            pickable=True, auto_highlight=True),
        pdk.Layer("ColumnLayer", data=centers,
            get_position=["lon", "lat"], get_elevation="height",
            elevation_scale=0.5, radius=15000,
            get_fill_color="gdp_color",
            pickable=True, auto_highlight=True, extruded=True),
    ]

    deck = pdk.Deck(layers=layers,
        initial_view_state=pdk.ViewState(latitude=34, longitude=108, zoom=3.5, pitch=30),
        tooltip={"html": "<b>{name}</b><br/>GDP: {gdp_label}<br/>人口: {pop}万",
                 "style": {"backgroundColor": "#1a1f2e", "color": "#e5e7eb"}},
        map_style=None)
    return deck.to_html(as_string=True)
