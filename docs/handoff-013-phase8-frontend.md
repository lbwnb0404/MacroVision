# Handoff — Phase 8 分析扩展前端

**日期**：2025-06-18
**分支**：main

## 当前状态

Phase 8（分析扩展前端：预测期选择器 + 新增指标 + 政策事件标注）全部完成。

### 变更摘要

| 模块 | 文件 | 变更 |
|------|------|------|
| 预测中心 | `dashboard/pages/forecast.py` | 新增 6/12/24 月预测期选择器 + 实际值列 + 历史叠加 |
| 概览页 | `dashboard/pages/overview.py` | KPI 卡片从 6 个扩展为全部 13 个指标 |
| 事件标注 | `dashboard/components/event_annotations.py` | 新建，政策事件叠加（4 色垂直线 + hover） |
| 指标详情 | `dashboard/pages/detail.py` | 趋势图叠加政策事件标注 |
| 概览趋势图 | `dashboard/pages/overview.py` | 趋势图叠加政策事件标注（import + 调用） |

### 新功能详情

#### 预测期选择器
- 下拉框选项：6 个月 / 12 个月 / 24 个月
- 选择后重新调用 Prophet 生成对应周期预测
- 趋势图标题显示当前期数
- 预测表格新增「实际值」列（若历史有后续数据）
- 对比显示预测与已有实际数据的差异

#### 新增指标（自动生效）
| 指标 | 名称 | 显示位置 |
|------|------|---------|
| lpr_1y | 贷款市场报价利率(1年期) | 首页 KPI + 详情页 + 对比页 |
| lpr_5y | 贷款市场报价利率(5年期) | 同上 |
| usdcny | 美元兑人民币汇率 | 同上 |

#### 政策事件标注
- 垂直线类型颜色：
  - 🔵 货币（lpr_adjust / rrr_cut）→ `#0071e3` 蓝
  - 🟢 财政（special_bond）→ `#34c759` 绿
  - 🟠 监管（real_estate）→ `#ff9f0a` 橙
- hover 显示事件标题 + 说明 + 类型标签
- 自动过滤时间范围，只显示数据区间内的事件

### 验证结果

| 检查项 | 结果 |
|--------|------|
| `/dashboard/forecast` — 预测期切换 | ✅ HTTP 200 |
| `/dashboard/detail` — 事件垂直线 | ✅ HTTP 200 |
| `/dashboard` — 13 指标 KPI 卡片 | ✅ HTTP 200 (302→200) |
| `pytest test_phase8.py -k "not forecast"` | ✅ 7 passed |
| 事件数据 | ✅ 30 条，4 类型 |
| 代码行数 (app.py/overview/detail/forecast) | ✅ 均 < 200 行 |

### 启动命令

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
python app.py
# → http://127.0.0.1:8050
# 着陆页 → 进入仪表盘
# 预测中心 → 切换预测期数 6/12/24
# 详情/概览 → 趋势图上有彩色事件竖线
```
