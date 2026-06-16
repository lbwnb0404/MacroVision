# MacroVision — 项目计划 v1.0

## 项目概述

| 项 | 内容 |
|----|------|
| 名称 | MacroVision |
| 定位 | 从数据采集到可视化分析的全链路宏观经济监测平台 |
| 参考 | redash (28k⭐) + Prophet (18k⭐) + Plotly Dash (18k⭐) |
| 技术栈 | Python 3.11+ / Plotly Dash / Prophet / pandas / loguru / SQLite |
| 最终交付 | 本地可运行的暗色金融终端风仪表盘 + Docker 镜像 + 公网链接 |
| 预计周期 | 12 周，每周 8-12 小时 |

## 核心决策

| 决策 | 选择 |
|------|------|
| 可视化框架 | Plotly Dash |
| 数据策略 | Phase 1-4 内置 CSV 样例数据，Phase 5 切换实时 API |
| 视觉主题 | 暗色 Bloomberg 金融终端风（底色 #0b0f19） |
| 页面结构 | 5 页（概览/详情/预测/对比/异常） |
| 部署 | Phase 1-4 裸跑，Phase 5 Docker + 云部署 |

## Phase 1：项目脚手架（第 1-2 周）

**目标**：项目启动，暗色主题可见，数据框架就绪。

- 创建目录结构 + Git 初始化 + requirements.txt
- 创建 `indicators.yaml`，定义首批 10 个经济指标
- 搭建 Dash app 骨架：暗色 global CSS + 占位首页
- 实现 `BaseFetcher` 抽象基类
- 实现 `CSVFetcher`（从 CSV 读取）
- 编写首批示例数据 CSV（CPI/PPI/PMI/GDP/M2 各 36 个月）
- 实现 `data_service` 统一接口
- 单元测试：test_fetcher.py / test_data_service.py

## Phase 2：分析引擎（第 3-4 周）

**目标**：统计/预测/异常检测三模块可独立运行。

- 统计描述：均值/方差/滚动窗口/环比/同比/相关性矩阵
- Prophet 预测：自动频率检测 + 中国春节效应 + 未来 6 月预测
- 异常检测：3σ + IQR 双方法
- CLI 验证：`python cli.py predict CPI`
- 单元测试：每个模块 2-3 个测试

## Phase 3：仪表盘页面（第 5-8 周）

**目标**：5 个页面，Bloomberg 风格。

- 全局框架：顶部状态栏 + 侧边导航 + 暗色 CSS + 玻璃态 KPI 卡片
- 首页概览：KPI 卡片网格 + 主趋势图
- 指标详情：单选指标 → 大图 + 预测线 + 置信区间 + 统计信息
- 预测中心：Prophet 分解四图联动 + 预测数值表
- 指标对比：多选叠加图 + 滚动相关性热力图
- 异常检测：异常点标注趋势图 + 健康度矩阵

## Phase 4：进阶功能（第 9-10 周）

- APScheduler 定时数据刷新
- PDF 报告导出（weasyprint）
- 截图 + 录屏
- README.md 完整文档

## Phase 5：上线打磨（第 11-12 周）

- Dockerfile + docker-compose.yml
- 切换实时 API：AKShareFetcher
- 云部署 → 公网链接
- 全量测试通过
- 结项复盘
