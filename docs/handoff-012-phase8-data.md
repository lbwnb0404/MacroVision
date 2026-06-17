# Handoff — Phase 8 分析扩展

**日期**：2025-06-18
**分支**：main

## 当前状态

Phase 8（分析扩展：预测周期 / 数据源检修 / 新增指标 / 政策事件）全部完成。

### 变更摘要

| 模块 | 文件 | 变更 |
|------|------|------|
| 预测器 | `analytics/forecasters.py` | `forecast()` 默认 `periods=12`，支持 6/12/24 |
| 指标定义 | `config/indicators.yaml` | CPI 改用 `macro_china_cpi`（更新至2026-05），新增 3 个指标 |
| AKShare 获取器 | `data/fetchers/akshare_fetcher.py` | 增强列匹配：支持 `TRADE_DATE`、datetime 类型列、LPR/美元关键词 |
| 政策事件 | `data/events/event_loader.py` | `load_events()` / `get_events_for_range()` / `get_event_types()` |
| 事件 CSV | `data/events/policy_events.csv` | 30 条近年重大政策事件 |
| 测试 | `tests/test_phase8.py` | 10 个测试覆盖新功能 |

### 数据源检修结果

| 指标 | 原函数 | 新函数 | 最新数据 | 变化 |
|------|--------|--------|----------|------|
| CPI | `macro_china_cpi_monthly` | `macro_china_cpi` | **2026-05** ↑ | 从 2025-08 推进 9 个月 |
| 失业率 | `macro_china_urban_unemployment` | `source: none` (CSV回退) | — | AKShare 接口持续不可用 |
| LPR 1Y | 新增 | `macro_china_lpr` → LPR1Y | 2026-05, last=3.0% | 1534 行 |
| LPR 5Y | 新增 | `macro_china_lpr` → LPR5Y | 2026-05, last=3.5% | 82 行 |
| USDCNY | 新增 | `currency_boc_sina` | 2023-11, last=7.28 | 180 行 |

### 预测期支持

```python
forecast(df, periods=6)   # 6 个月
forecast(df, periods=12)  # 12 个月（默认）
forecast(df, periods=24)  # 24 个月
```

### 政策事件

30 条事件（2025-03 ~ 2018-04），类型：lpr_adjust / rrr_cut / real_estate / special_bond

### 验证

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
python -m pytest tests/test_phase8.py -v -k "not forecast"   # 7 passed (快)
python -m pytest tests/test_phase8.py::TestForecastPeriods::test_forecast_24_periods -v  # 1 passed (~50s)
python -c "from data.events.event_loader import load_events; df=load_events(); print(f'{len(df)} events')"
```
