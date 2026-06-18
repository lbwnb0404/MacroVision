"""PDF 报告导出 — 使用 fpdf2 生成指标分析报告
依赖: pip install fpdf2 plotly
"""
import io
from datetime import datetime
from pathlib import Path

import plotly.graph_objects as go
from fpdf import FPDF
from loguru import logger

from analytics.descriptors import basic_stats, mom_change, yoy_change
from analytics.forecasters import forecast as prophet_forecast
from data.data_service import get_data, get_indicator

REPORT_DIR = Path(__file__).resolve().parent.parent / "reports"


class ReportPDF(FPDF):
    """自定义 PDF 报告：暗色主题风格，支持中文"""

    def __init__(self):
        super().__init__()
        # 注册中文字体（Windows 系统字体）
        self.add_font("yh", "", "C:/Windows/Fonts/msyh.ttc", uni=True)
        self.add_font("yh", "B", "C:/Windows/Fonts/msyhbd.ttc", uni=True)

    def header(self):
        self.set_font("yh", "B", 10)
        self.set_text_color(0, 212, 170)
        self.cell(0, 8, "MacroVision - 宏观经济分析报告", align="C")
        self.ln(12)

    def footer(self):
        self.set_y(-15)
        self.set_font("yh", "", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"第 {self.page_no()} 页 | 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}", align="C")


def generate_report(indicator_id: str, output_path: str | Path | None = None) -> Path | None:
    """生成单个指标的 PDF 分析报告

    Args:
        indicator_id: 指标 ID
        output_path: 输出路径，默认 reports/{indicator_id}_{日期}.pdf

    Returns:
        生成的 PDF 路径，失败返回 None
    """
    try:
        df = get_data(indicator_id)
        ind = get_indicator(indicator_id)
        if df.empty or ind is None:
            logger.warning(f"报告生成失败: 指标 {indicator_id} 无数据")
            return None

        name = ind["name"]
        unit = ind.get("unit", "")
        REPORT_DIR.mkdir(exist_ok=True)

        if output_path is None:
            today = datetime.now().strftime("%Y%m%d")
            output_path = REPORT_DIR / f"{indicator_id}_{today}.pdf"

        pdf = ReportPDF()
        pdf.set_auto_page_break(auto=True, margin=20)
        pdf.add_page()

        # ── 标题页 ──
        pdf.set_font("yh", "B", 20)
        pdf.set_text_color(229, 231, 235)
        pdf.cell(0, 15, name, align="C")
        pdf.ln(8)
        pdf.set_font("yh", "", 12)
        pdf.set_text_color(156, 163, 175)
        pdf.cell(0, 8, f"指标 ID: {indicator_id}  |  单位: {unit}", align="C")
        pdf.ln(15)

        # ── 基本统计量 ──
        pdf.set_font("yh", "B", 14)
        pdf.set_text_color(0, 212, 170)
        pdf.cell(0, 10, "基本统计量", align="L")
        pdf.ln(10)
        stats = basic_stats(df)
        pdf.set_font("yh", "", 10)
        pdf.set_text_color(229, 231, 235)
        for k, v in stats.items():
            pdf.cell(60, 7, f"{k}: {v}")
            if list(stats.keys()).index(k) % 3 == 2:
                pdf.ln()
        pdf.ln(10)

        # ── 插入趋势图 ──
        pdf.set_font("yh", "B", 14)
        pdf.set_text_color(0, 212, 170)
        pdf.cell(0, 10, "历史趋势", align="L")
        pdf.ln(10)
        chart_img = _render_chart_to_bytes(indicator_id, name, unit)
        if chart_img:
            pdf.image(chart_img, x=10, w=180)
        pdf.ln(5)

        # ── 预测结果 ──
        pdf.set_font("yh", "B", 14)
        pdf.set_text_color(0, 212, 170)
        pdf.cell(0, 10, "预测结果（未来 6 期）", align="L")
        pdf.ln(10)
        forecast_result = prophet_forecast(df, periods=6)
        if not forecast_result.empty:
            last_hist = df["date"].max()
            future = forecast_result[forecast_result["date"] > last_hist]
            pdf.set_font("yh", "B", 10)
            pdf.set_text_color(156, 163, 175)
            pdf.cell(40, 7, "日期")
            pdf.cell(40, 7, "预测值")
            pdf.cell(40, 7, "置信下限")
            pdf.cell(40, 7, "置信上限")
            pdf.ln()
            pdf.set_font("yh", "", 10)
            pdf.set_text_color(229, 231, 235)
            for _, row in future.iterrows():
                pdf.cell(40, 7, str(row["date"].date()))
                pdf.cell(40, 7, f"{row['预测值']:.2f}")
                pdf.cell(40, 7, f"{row['置信下限']:.2f}")
                pdf.cell(40, 7, f"{row['置信上限']:.2f}")
                pdf.ln()

        pdf.output(str(output_path))
        logger.info(f"报告已生成: {output_path}")
        return Path(output_path)

    except Exception as exc:
        logger.error(f"报告生成失败 {indicator_id}: {exc}")
        return None


def _render_chart_to_bytes(indicator_id: str, name: str, unit: str) -> bytes | None:
    """将 Plotly 趋势图渲染为 PNG 字节流"""
    try:
        df = get_data(indicator_id)
        if df.empty:
            return None
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df["date"], y=df["value"],
            mode="lines+markers", name=name,
            line=dict(color="#00d4aa", width=2),
        ))
        fig.update_layout(
            title=name, template="plotly_dark",
            xaxis=dict(title="日期"), yaxis=dict(title=unit),
            width=700, height=300, margin=dict(l=40, r=20, t=40, b=40),
        )
        img_bytes = fig.to_image(format="png")
        return img_bytes
    except Exception as exc:
        logger.warning(f"图表渲染失败: {exc}")
        return None
