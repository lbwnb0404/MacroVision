# Handoff — Phase 5 实时数据接入完成

**日期**：2025-06-17
**分支**：main

## 当前状态

Phase 5（实时数据接入）全部完成。

### 新增/变更

| 模块 | 文件 | 说明 |
|------|------|------|
| AKShare 获取器 | `data/fetchers/akshare_fetcher.py` | 8/10 中国宏观指标实时获取，含中文日期解析 |
| FRED 获取器 | `data/fetchers/fred_fetcher.py` | 7 个 FRED 系列映射，需 API Key |
| 数据服务重构 | `data/data_service.py` | 实时优先 → TTL 缓存(600s) → CSV 回退 |
| API 映射 | `config/indicators.yaml` | 新增 live 字段（source/func/col_value） |
| 环境变量 | `.env.example` | FRED_API_KEY 配置模板 |

### 实时数据覆盖

| 指标 | 数据源 | 行数 | 时间范围 |
|------|--------|------|----------|
| CPI | AKShare ✅ | 354 | 1996-02 ~ 2025-08 |
| PPI | AKShare ✅ | 245 | 2006-01 ~ 2026-05 |
| PMI | AKShare ✅ | 221 | 2008-01 ~ 2026-05 |
| GDP | AKShare ✅ | 81 | 2006-01 ~ 2026-01 |
| M2 | AKShare ✅ | 221 | 2008-01 ~ 2026-05 |
| 零售 | AKShare ✅ | 191 | 2008-01 ~ 2026-05 |
| 贸易 | AKShare ✅ | 531 | 1981-02 ~ 2025-08 |
| 工业 | AKShare ✅ | 405 | 1990-03 ~ 2025-08 |
| 失业率 | CSV ⚠️ | 36 | AKShare API 不稳定，自动回退 |
| 固投 | CSV ⚠️ | 36 | 无 AKShare 接口 |

### 数据优先级

```
get_data(indicator_id)
  ├─ ① 缓存命中且未过期(TTL=600s) → 直接返回
  ├─ ② 配置了 AKShare 源 → 实时获取
  ├─ ③ 配置了 FRED 源（有 API Key）→ 实时获取
  └─ ④ 无实时源或失败 → CSV 文件回退
```

### 测试结果

```
35 快速测试 passed（11s）
 6 Prophet 测试 passed（113s）
━━━━━━━━━━━━━━━━━━━
41 total passed
```

### 配置 FRED API（可选）

```powershell
# 1. 复制 .env.example 为 .env
# 2. 填入 FRED API Key（免费申请: https://fred.stlouisfed.org/docs/api/api_key.html）
copy .env.example .env
```

## 项目总览（全部 5 个 Phase 完成）

| Phase | 状态 | 内容 |
|-------|------|------|
| Phase 1 | ✅ 完成 | 脚手架 + 数据管道 |
| Phase 2 | ✅ 完成 | 分析引擎（统计/预测/检测）|
| Phase 3 | ✅ 完成 | 仪表盘 5 个页面 |
| Phase 4 | ✅ 完成 | 定时调度 + PDF 导出 + 文档 |
| Phase 5 | ✅ 完成 | 实时数据接入（AKShare + FRED）|
