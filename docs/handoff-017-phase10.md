# Handoff — Phase 10 分析深度 × 数据组织 × 体验优化

**日期**：2025-06-18
**分支**：main

## 当前状态

Phase 10（B/C/D/E）全部完成。

### B — VAR 模型 + 格兰杰因果检验

| 文件 | 功能 |
|------|------|
| `analytics/var.py` (120行) | `fit_var()` / `forecast_var()` / `plot_irf()` |
| `analytics/causality.py` (57行) | `granger_test()` → DataFrame(lag/F/p/结论) |
| `tests/test_var.py` | 3 测试 |
| `tests/test_causality.py` | 3 测试 |

### C — 指标分类 + 二级菜单

| 变更 | 说明 |
|------|------|
| `config/indicators.yaml` | 16 个指标全部新增 `category` 字段（6 大类） |
| `dashboard/pages/econometric.py` (144行) | 第 7 页「计量分析」：VAR 选择器 + 联合预测 + 格兰杰检验 + 脉冲响应 |
| `app.py` | 侧边栏新增「🔬 计量」页面入口 + 告警区域 + 告警轮询 |
| `dashboard/pages/overview.py` | KPI 卡片按分类分组展示 |

### D — 新增行业指标

| 指标 | ID | 数据源 | 说明 |
|------|----|--------|------|
| 房地产销售价格指数 | `real_estate` | AKShare | `macro_china_real_estate` |
| 汽车月销量 | `auto_sales` | CSV 模拟 | AKShare 无直接月度总量接口 |
| 全国发电量 | `electricity` | CSV 模拟 | AKShare 无直接月度总量接口 |

### E — 阈值告警 + 日期选择器

| 文件 | 功能 |
|------|------|
| `config/thresholds.yaml` | 6 个指标告警阈值（CPI/PMI/M2/GDP/失业率/消费） |
| `data/thresholds.py` (67行) | `load_thresholds()` / `check_threshold()` / `get_active_alerts()` |
| `app.py` | 顶部状态条新增告警区域，`dcc.Interval` 30 秒轮询 |
| `detail.py` | 图表上方新增 `dcc.DatePickerRange`，选择后过滤数据范围 |

### 测试

```
37 passed in 2s（离线测试）
6 VAR + causality + 8 cache + 9 descriptor + 6 detector + 5 validator + 3 geo
```
