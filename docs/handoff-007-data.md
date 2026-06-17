# Handoff — Phase 6 数据透明度 × 时效性管理

**日期**：2025-06-17
**分支**：main

## 当前状态

Phase 6（后端数据层：时效性管理、并行刷新、数据校验）全部完成。

### 新增/变更

| 模块 | 文件 | 行数 | 功能 |
|------|------|------|------|
| 指标定义 | `config/indicators.yaml` | 146 | 新增 `expected_day` + `source_label` |
| 数据模型 | `data/models.py` | 43 | `SourceInfo` + `FreshnessSummary` dataclass |
| 时效性管理 | `data/freshness.py` | 191 | `get_source_info` / `get_freshness_summary` / `refresh_all` / `get_last_refresh_time` |
| 数据服务 | `data/data_service.py` | 119 | 拆分瘦身（< 200 行），纯净数据获取 |
| 数据校验 | `data/validators.py` | 97 | 10 个指标合理范围 + `validate` / `validate_all` |
| 调度器 | `data/scheduler.py` | 36 | 主动触发 `trigger_refresh`，不操作前端 |
| 测试 | 2 新文件 | 125 | 8 个新测试覆盖时效性 + 校验 |

### 数据流

```
app.py 启动
  └─ scheduler.start_scheduler()
       └─ APScheduler 每 30min
            └─ trigger_refresh()
                 └─ refresh_all()      ← 并行 5 线程，15 秒超时
                      ├─ AKShareFetcher.fetch()  # 8 个指标并行
                      ├─ CSV fallback
                      ├─ validate_all()           # 自动校验
                      └─ 更新 _DATA_CACHE + _LAST_REFRESH_TIME

前端调用
  ├─ get_source_info(id)       → SourceInfo（单指标时效）
  ├─ get_freshness_summary()   → FreshnessSummary（全局汇总）
  └─ get_data(id)              → DataFrame（缓存命中直接返回）
```

### 测试结果

```
50 快速测试 passed（26s）
 6 Prophet 测试 passed（109s）
━━━━━━━━━━━━━━━━━━━
56 total passed
```

### 新增配置

```yaml
# config/indicators.yaml 新增字段示例
indicators:
  - id: cpi
    expected_day: 9
    source_label: 国家统计局
```

### 数据来源

| 指标 | 来源 | 预计发布日 |
|------|------|-----------|
| CPI | 国家统计局 | 每月 9 号 |
| PPI | 国家统计局 | 每月 9 号 |
| PMI | 国家统计局 | 每月 1 号 |
| GDP | 国家统计局 | 每季 15 号 |
| M2 | 中国人民银行 | 每月 12 号 |
| 零售 | 国家统计局 | 每月 15 号 |
| 固投 | 国家统计局 | 每月 15 号 |
| 贸易 | 海关总署 | 每月 10 号 |
| 工业 | 国家统计局 | 每月 15 号 |
| 失业率 | 国家统计局 | 每月 15 号 |
