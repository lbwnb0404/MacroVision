# 已知问题

## 已修复

- 2025-06-17: Flask `send_from_directory` 在 Windows+Dash 环境下返回 500。修复：改为直接 `filepath.read_bytes()` + 手动 Content-Type。
- 2025-06-17: 着陆页 iframe 中 Three.js 无法运行。根因：Dash 的 `srcDoc` 方式加载的 HTML 中脚本执行受限。修复：改为 Flask 独立路由 `/` 直接返回 landing.html，Dash 路由改为 `/dashboard/`，按钮用 `window.location.href` 直接跳转。
- 2025-06-17: 侧边栏 CSS hover 不触发。根因：CSS `.sidebar-trigger:hover ~ .sidebar` 在特定布局中不工作。修复：添加 JS 兜底（鼠标左边缘 30px 触发）。

## 未修复

- AKShare 获取 unemployment 数据失败 (JSON 解析错误)，自动回退到 CSV 模拟数据。
