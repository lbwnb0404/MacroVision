"""MacroVision CLI — Phase 2 分析引擎验证入口

用法:
    python cli.py describe <indicator_id>   # 统计描述
    python cli.py predict  <indicator_id>   # Prophet 预测
    python cli.py detect   <indicator_id>   # 异常检测
"""
import sys
from pathlib import Path

# 将项目根目录加入 sys.path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from loguru import logger

from analytics.descriptors import basic_stats, mom_change, yoy_change
from analytics.forecasters import forecast
from analytics.detectors import detect_3sigma, detect_iqr, health_score
from data.data_service import get_data, get_indicator


def cmd_describe(indicator_id: str):
    """打印基本统计量 + 环比 + 同比"""
    df = get_data(indicator_id)
    if df.empty:
        print(f"错误: 指标 {indicator_id} 无数据")
        return 1

    ind = get_indicator(indicator_id)
    name = ind["name"] if ind else indicator_id
    print(f"\n{'='*50}")
    print(f"  统计描述 — {name} ({indicator_id})")
    print(f"{'='*50}")

    stats = basic_stats(df)
    for k, v in stats.items():
        print(f"  {k}: {v}")

    print(f"\n--- 环比（后 5 期）---")
    mom = mom_change(df).tail(5)
    for _, row in mom.iterrows():
        print(f"  {row['date'].date()} | {row['value']:8.2f} | 环比 {row['环比(%)']:6.2f}%")

    print(f"\n--- 同比（后 5 期）---")
    yoy = yoy_change(df).tail(5)
    for _, row in yoy.iterrows():
        print(f"  {row['date'].date()} | {row['value']:8.2f} | 同比 {row['同比(%)']:6.2f}%")

    return 0


def cmd_predict(indicator_id: str):
    """运行 Prophet 预测并打印结果"""
    df = get_data(indicator_id)
    if df.empty:
        print(f"错误: 指标 {indicator_id} 无数据")
        return 1

    ind = get_indicator(indicator_id)
    name = ind["name"] if ind else indicator_id
    print(f"\n{'='*50}")
    print(f"  Prophet 预测 — {name} ({indicator_id})")
    print(f"{'='*50}")

    result = forecast(df, periods=6)
    if result.empty:
        print("  预测失败，请查看日志")
        return 1

    # 只打印未来预测部分
    last_hist = df["date"].max()
    future = result[result["date"] > last_hist]
    print(f"\n  未来 {len(future)} 期预测:")
    print(f"  {'日期':<14s} {'预测值':<10s} {'置信下限':<10s} {'置信上限':<10s}")
    print(f"  {'-'*44}")
    for _, row in future.iterrows():
        print(f"  {row['date'].date()!s:<14s} {row['预测值']:<10.2f} {row['置信下限']:<10.2f} {row['置信上限']:<10.2f}")

    return 0


def cmd_detect(indicator_id: str):
    """运行异常检测并打印异常点"""
    df = get_data(indicator_id)
    if df.empty:
        print(f"错误: 指标 {indicator_id} 无数据")
        return 1

    ind = get_indicator(indicator_id)
    name = ind["name"] if ind else indicator_id
    print(f"\n{'='*50}")
    print(f"  异常检测 — {name} ({indicator_id})")
    print(f"{'='*50}")

    sigma_result = detect_3sigma(df)
    iqr_result = detect_iqr(df)

    anomalies_sigma = sigma_result[sigma_result["is_anomaly"]]
    anomalies_iqr = iqr_result[iqr_result["is_anomaly"]]

    print(f"\n  3σ 法: {len(anomalies_sigma)} 个异常点")
    if not anomalies_sigma.empty:
        for _, row in anomalies_sigma.iterrows():
            print(f"    {row['date'].date()} | {row['value']:.2f}")

    print(f"\n  IQR 法: {len(anomalies_iqr)} 个异常点")
    if not anomalies_iqr.empty:
        for _, row in anomalies_iqr.iterrows():
            print(f"    {row['date'].date()} | {row['value']:.2f}")

    score = health_score(df)
    print(f"\n  健康度评分: {score}/100")

    return 0


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1

    command = sys.argv[1].lower()
    indicator_id = sys.argv[2].lower()

    commands = {
        "describe": cmd_describe,
        "predict": cmd_predict,
        "detect": cmd_detect,
    }

    handler = commands.get(command)
    if handler is None:
        print(f"未知命令: {command}")
        print(__doc__)
        return 1

    logger.remove()
    return handler(indicator_id)


if __name__ == "__main__":
    sys.exit(main())
