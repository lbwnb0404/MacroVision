# Handoff — Phase 3 仪表盘页面完成

**日期**：2025-06-17
**分支**：main
**最后 commit**：（待提交）

## 当前状态

Phase 3（5 个 Bloomberg 风格仪表盘页面）全部完成。

### 已完成

| 页面 | 文件 | 功能 |
|------|------|------|
| 全局框架 | `app.py` + `global.css` | 薄入口模式、侧边导航、状态栏、玻璃态 KPI 卡片 |
| 概览 | `dashboard/pages/overview.py` | 顶部状态栏 + 6 个 KPI 卡片 + 指标选择器 + 主趋势图 |
| 详情 | `dashboard/pages/detail.py` | 单选指标 → 大图 + Prophet 预测线 + 80% 置信区间 + 6 个统计卡片 |
| 预测中心 | `dashboard/pages/forecast.py` | 分解四图（趋势/年季节/周季节/残差）+ 预测数值表 |
| 对比 | `dashboard/pages/compare.py` | 多选叠加趋势图 + 相关性热力图（colorbar -1~1） |
| 异常检测 | `dashboard/pages/anomaly.py` | 3σ/IQR 双方法异常标注 + 全量指标健康度矩阵 |

### 架构变更

- `app.py` 从 199 行简化为 **111 行**薄入口
- 5 个页面逻辑拆分到 `dashboard/pages/*.py`（每个 ≤153 行）
- 回调统一注册：`dashboard/pages/__init__.py → register_all_callbacks(app)`
- CSS 新增玻璃态效果、健康度矩阵、状态栏、统计网格样式

### 测试结果

```
41 passed in ~110s（含 Prophet 采样耗时）
```

### 启动验证

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
python app.py                  # → http://127.0.0.1:8050
pytest tests/ -v               # → 41 passed
```

## 下一步（Phase 4 — 进阶功能）

1. APScheduler 定时数据刷新
2. PDF 报告导出（weasyprint）
3. 截图 + 录屏
4. README.md 完整文档

## Phase 5（上线打磨）

1. Dockerfile + docker-compose.yml
2. 切换实时 API：AKShareFetcher
3. 云部署 → 公网链接
4. 全量测试通过
