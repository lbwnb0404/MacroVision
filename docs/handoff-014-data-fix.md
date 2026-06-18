# Handoff — Phase 8b 数据源全面检修

**日期**：2025-06-18
**分支**：main

## 当前状态

数据源全面检修完成。

### 修复清单

| 指标 | 问题 | 修复 | 效果 |
|------|------|------|------|
| **GDP** | 返回绝对值(亿元) + 60行重复 | 改用 `macro_china_gdp_yearly` → 同比% | ✅ 59行, last=5.2%, 无重复 |
| **USDCNY** | 停更于2023-11 | 改用 `currency_boc_safe` → 7987行 | ✅ 更新至 **2026-06-18**, last=6.81 |
| **trade** | 校验证器范围过窄 | 范围从 [-50,100] 放宽至 [-500,2000] | ✅ |
| **全部指标** | 部分数据同日期多行 | BaseFetcher._normalize + AKShareFetcher 新增去重 | ✅ 全部 0 重复 |
| **fai** | CSV 回退 | AKShare 无可用的实时接口，保持 CSV | ⚠️ 已确认无法解决 |
| **unemployment** | CSV 回退 | AKShare 接口持续不可用，保持 CSV | ⚠️ 已确认无法解决 |

### 数据源最新状态（全部 13 指标）

| 指标 | 函数 | 行数 | 最新日期 | 最新值 | 重复 |
|------|------|------|----------|--------|------|
| CPI | `macro_china_cpi` | 221 | 2026-05 | 1.2% | 0 |
| PPI | `macro_china_ppi` | 245 | 2026-05 | 3.9% | 0 |
| PMI | `macro_china_pmi` | 221 | 2026-05 | 50.0 | 0 |
| GDP | `macro_china_gdp_yearly` | 59 | 2025-07 | 5.2% | 0 ✅ |
| M2 | `macro_china_money_supply` | 221 | 2026-05 | 8.6% | 0 |
| 零售 | `macro_china_consumer_goods_retail` | 191 | 2026-05 | -0.6% | 0 |
| 固投 | CSV 回退 | 36 | 2025-05 | 3.0% | 0 |
| 贸易 | `macro_china_trade_balance` | 531 | 2025-08 | 982.4亿 | 0 |
| 工业 | `macro_china_industrial_production_yoy` | 405 | 2025-08 | 5.7% | 0 |
| 失业率 | CSV 回退 | 36 | 2025-05 | 5.7% | 0 |
| LPR 1Y | `macro_china_lpr` | 1534 | 2026-05 | 3.0% | 0 |
| LPR 5Y | `macro_china_lpr` | 82 | 2026-05 | 3.5% | 0 |
| USDCNY | **`currency_boc_safe`** | **7987** | **2026-06-18** | **6.81** | 0 ✅ |

### 核心改动

```diff
- config/indicators.yaml: gdp.func = macro_china_gdp
+ config/indicators.yaml: gdp.func = macro_china_gdp_yearly

- config/indicators.yaml: usdcny.func = currency_boc_sina
+ config/indicators.yaml: usdcny.func = currency_boc_safe

+ data/fetchers/base_fetcher.py: _normalize 末尾新增去重
+ data/fetchers/akshare_fetcher.py: fetch_raw 末尾新增去重(date分组取均值)
```

### 验证

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
python -c "from data.data_service import get_data; df=get_data('gdp'); print('GDP YoY:', df['value'].iloc[-1])"
python -c "from data.data_service import get_data; df=get_data('usdcny'); print('USDCNY:', df['date'].max(), df['value'].iloc[-1])"
pytest tests/ --ignore=tests/test_forecasters.py -v
```
