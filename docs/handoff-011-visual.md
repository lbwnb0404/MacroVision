# Handoff — Phase 7 Apple 深色科技风视觉升级

**日期**：2025-06-17
**分支**：main

## 当前状态

Apple 深色科技风视觉升级 + 粒子着陆页 + 侧边栏自动隐藏 + 路由迁移全部完成。

### 变更摘要

| 模块 | 文件 | 变更 |
|------|------|------|
| Three.js | `landing/js/*.js` (5 文件) | three.min.js(589KB) + OrbitControls + EffectComposer + RenderPass + UnrealBloomPass |
| 着陆页 | `landing/landing.html` | 8000 粒子 + TorusKnot + UnrealBloomPass + 鼠标交互 + 按钮 postMessage |
| 静态资源 | `dashboard/assets/js/*.js` | 同上 5 文件，Dash 静态目录 |
| 应用入口 | `app.py` | 路由迁移 `/`→landing iframe, `/dashboard`→仪表盘; postMessage JS; 侧边栏触发区 |
| 全局样式 | `dashboard/assets/global.css` | Apple 深色科技风全面改造 |

### 路由结构

```
/                       → 全屏粒子着陆页 (landing.html iframe)
/dashboard              → 仪表盘概览
/dashboard/detail       → 指标详情
/dashboard/forecast     → 预测中心
/dashboard/compare      → 指标对比
/dashboard/anomaly      → 异常检测
/dashboard/datasource   → 数据源状态
```

### 视觉升级清单

| 项目 | 旧值 | 新值 |
|------|------|------|
| 底色 | `#0b0f19` | `#000000` |
| 强调色 | `#00d4aa` 青绿 | `#0071e3` 苹果蓝 |
| 卡片 | 纯色 `#1a1f2e` | `rgba(255,255,255,0.05)` 毛玻璃 + `backdrop-filter: blur(20px)` |
| 卡片圆角 | 8px | 16px |
| KPI 悬浮 | 边框微亮 | 上移 2px + 蓝色光晕 |
| 标题字号 | 1.5rem | 1.8rem (+20%) |
| 状态条背景 | `rgba(11,15,25,0.92)` + blur(8px) | `rgba(0,0,0,0.6)` + blur(30px) |
| 刷新按钮 | 青绿底黑字 | 蓝底白字 + 8px 圆角 |

### 侧边栏交互

- 默认隐藏（`translateX(-100%)`），宽度 48px 只显示 emoji
- 鼠标碰左边缘 24px 触发区 → 侧边栏滑出（180px 宽）
- `transition: transform 0.3s cubic-bezier(0.4,0,0.2,1)`
- 毛玻璃背景 `rgba(0,0,0,0.7)` + `blur(30px)`

### 验证结果

| 检查项 | 结果 |
|--------|------|
| `/` → 着陆页 | ✅ HTTP 200 (4486 bytes) |
| `/assets/js/three.min.js` | ✅ HTTP 200 (603KB) |
| `/dashboard` → 仪表盘 | ✅ HTTP 200 |
| `/dashboard/detail` | ✅ HTTP 200 |
| `/dashboard/forecast` | ✅ HTTP 200 |
| `pytest test_geo + test_freshness` | ✅ 22 passed |
| 服务器日志 | ✅ 无 ERROR / Traceback |
| app.py 行数 | ✅ 195 行 (<200) |

### 启动命令

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
python app.py
# 浏览器 → http://127.0.0.1:8050
# 全屏粒子着陆页 → 点击「⚡ 进入仪表盘」→ /dashboard
# 鼠标碰左边缘 → 侧边栏滑出
```
