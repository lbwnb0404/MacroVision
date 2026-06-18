# Handoff — Phase 9 性能优化 + 工程化

**日期**：2025-06-18
**分支**：main

## 当前状态

Phase 9（SQLite 持久化缓存 + 3D 懒加载 + pre-commit + CI）全部完成。

### P9-A：数据持久化缓存

| 组件 | 文件 | 说明 |
|------|------|------|
| SQLite 缓存引擎 | `data/storage/cache_db.py` | data_cache + forecast_cache 双表，WAL 模式 |
| 数据服务改造 | `data/data_service.py` | get_data 优先读 SQLite(<10ms)，refresh_cache() 后台更新 |
| 预测结果缓存 | `analytics/forecasters.py` | 相同指标+期数直接读缓存，避免 Prophet 重算 |
| 调度器改造 | `data/scheduler.py` | 启动不拉数据（直接读缓存），后台每 30min 刷新 |
| 测试 | `tests/test_cache.py` | 8 个测试覆盖读写/过期/清除 |

**启动速度**：从 ~7 秒（AKShare 网络拉取）→ **<10ms**（SQLite 直读）

### P9-B：3D 地球懒加载

- `overview.py` 初始 `srcDoc=""`（占位空），点击按钮才调用 `create_globe()`
- 之前页面加载时即生成 2.4MB pydeck HTML → 仅在点击时生成

### P9-C：pre-commit + CI

| 组件 | 文件 | 说明 |
|------|------|------|
| pre-commit 配置 | `.pre-commit-config.yaml` | trailing-whitespace / end-of-file-fixer / check-yaml / check-added-large-files |
| GitHub CI | `.github/workflows/ci.yml` | push 到 main 触发，只跑离线测试 |

### 文件清单（新增/变更）

```
data/storage/cache_db.py          # SQLite 缓存引擎
tests/test_cache.py               # 缓存测试 8 个
.pre-commit-config.yaml           # pre-commit 钩子配置
.github/workflows/ci.yml          # GitHub Actions
data/data_service.py              # 改造：SQLite 优先
data/scheduler.py                 # 改造：后台缓存刷新
analytics/forecasters.py          # 改造：预测结果缓存
dashboard/pages/overview.py       # 改造：3D 懒加载
```

### 测试

```
52 passed in 8s（离线测试，无需网络）
 8 cache tests
 9 descriptor tests
 6 detector tests
13 geo tests
11 fetcher tests
 5 validator tests
```
