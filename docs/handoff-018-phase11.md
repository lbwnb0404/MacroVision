# Handoff — Phase 11 前端升级：GSAP 着陆页 + 内容填充 + 技术架构页

**日期**：2025-06-18
**分支**：main

## 当前状态

Phase 11（着陆页多屏滚动 + 仪表盘内容填充 + 技术架构页）全部完成。

### A — 着陆页多屏滚动（GSAP ScrollTrigger）

| 特性 | 说明 |
|------|------|
| 5 屏滚动 | 第1屏粒子+标题 → 第2屏数据采集 → 第3屏智能分析 → 第4屏可视化 → 第5屏进入按钮 |
| scroll-snap | `y mandatory` 自动吸附 |
| GSAP 动画 | 每屏进入视口 `.fromTo()` 文字滑入 + 按钮缩放 |
| 右侧导航圆点 | 5 个点击跳转，滚动时自动高亮 |
| 顶部导航栏 | MacroVision 名称 + 4 个文字锚点 |
| 粒子 canvas | 仅首屏可见，滚动后渐隐 |
| GSAP 文件 | `landing/js/gsap.min.js` + `ScrollTrigger.min.js` |

### B — 仪表盘内容填充

| 变更 | 说明 |
|------|------|
| CSS 渐变背景 | `radial-gradient(ellipse at 50% 0%, #0a0a1a 0%, #000000 70%)` |
| 页面过渡 | `@keyframes pageFadeIn` 0.3s 淡入+上移 |
| 近期变动摘要 | overview.py 各指标最新环比变动（↑/↓/→ 彩色标注） |
| 最新政策事件 | overview.py 取最近 5 条事件 |
| 统计信息增强 | detail.py 新增中位数；descriptors.py 新增 median |

### C — 技术架构页

| 特性 | 说明 |
|------|------|
| 页面路由 | `/dashboard/techstack` 第 8 页 |
| 技术栈卡片 | 8 张毛玻璃卡片（Python/Dash/Prophet/VAR/因果/SQLite/AKShare/Scheduler） |
| Sankey 数据流图 | AKShare→Fetcher→SQLite→DataService→Dashboard |
| 数据来源表格 | 16 个指标的来源/频率/状态 |
| 中文日期格式 | detail.py xaxis `tickformat="%Y年%m月"` |

### 测试

```powershell
python app.py  # 启动正常
```
