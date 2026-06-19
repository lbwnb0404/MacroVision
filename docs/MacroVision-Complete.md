# MacroVision — 宏观经济智能仪表盘 完整文档

## 一、项目概览

### 目标

构建一个全链路的宏观经济监测平台，从数据采集、存储、分析到可视化展示，全部使用 Python 实现。面向应用经济学研究生复试/面试场景，展示编程能力 + 经济学功底。

### 核心能力

| 能力 | 说明 |
|------|------|
| 数据采集 | 自动从 AKShare 接口抓取 16 个中国经济指标 |
| 数据缓存 | SQLite 本地缓存，启动 <10ms，定时后台刷新 |
| 时序预测 | Facebook Prophet 模型，支持 6/12/24 月预测 |
| 多变量分析 | VAR 向量自回归 + 格兰杰因果检验 + 脉冲响应 |
| 异常检测 | 3σ + IQR 双方法联合标记 |
| 政策事件标注 | 33 条历史事件 + LPR 变动自动采集 |
| 可视化 | Plotly Dash 交互式仪表盘 · 8 个页面 |
| 着陆页 | GSAP 滚动动画 · Canvas 粒子系统 |
| PDF 导出 | 一键导出带图表的分析报告 |
| 工程化 | pre-commit 自动化检查 + GitHub Actions CI |

---

## 二、项目结构

```
macrovision/
├── app.py                          # 应用入口（Flask + Dash 路由）
├── AGENTS.md                       # AI 行为规范
├── requirements.txt                # Python 依赖
├── .pre-commit-config.yaml         # 自动化代码检查
├── .github/workflows/ci.yml        # CI 配置
│
├── config/
│   └── indicators.yaml             # 16 个经济指标定义（名称/来源/频率/分类）
│
├── data/
│   ├── __init__.py
│   ├── data_service.py             # 统一数据接口（优先缓存 → AKShare → CSV 回退）
│   ├── freshness.py                # 数据时效性管理
│   ├── models.py                   # SourceInfo / FreshnessSummary 数据类
│   ├── scheduler.py                # APScheduler 定时调度
│   ├── thresholds.py               # 阈值告警（CPI>5% 等）
│   ├── validators.py               # 数据合理性校验
│   ├── auto_maintenance.py         # 自动维护工具（LPR采集/报告/缓存清理）
│   │
│   ├── fetchers/
│   │   ├── base_fetcher.py         # 数据获取基类
│   │   ├── csv_fetcher.py          # CSV 回退获取器
│   │   ├── akshare_fetcher.py      # AKShare 实时数据获取器
│   │   └── fred_fetcher.py         # FRED 美国数据获取器
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   └── cache_db.py             # SQLite 缓存数据库
│   │
│   └── events/
│       ├── __init__.py
│       ├── event_loader.py         # 政策事件加载器
│       ├── policy_events.csv       # 政策事件数据（33 条）
│       └── auto_collector.py       # 事件自动采集（LPR 变动检测）
│
├── analytics/
│   ├── descriptors.py              # 统计描述（均值/中位数/环比/同比）
│   ├── forecasters.py              # Prophet 时序预测
│   ├── detectors.py                # 异常检测（3σ + IQR）
│   ├── var.py                      # VAR 向量自回归模型
│   └── causality.py                # 格兰杰因果检验
│
├── dashboard/
│   ├── assets/
│   │   └── global.css              # 全局 CSS（651 行，Apple 深色科技风）
│   │
│   ├── components/
│   │   ├── source_footer.py        # 来源标注复用组件
│   │   └── event_annotations.py    # 政策事件图表标注组件
│   │
│   └── pages/
│       ├── __init__.py             # 页面注册统一入口
│       ├── overview.py             # 概览页（KPI 卡片 + 趋势图 + 统计面板）
│       ├── detail.py               # 详情页（大图 + 预测 + 统计数据 + 解读）
│       ├── forecast.py             # 预测中心（Prophet 预测 + 周期选择）
│       ├── compare.py              # 对比页（多指标叠加）
│       ├── anomaly.py              # 异常检测页
│       ├── econometric.py          # 计量分析页（VAR + 格兰杰）
│       ├── datasource.py           # 数据源状态页
│       └── techstack.py            # 技术架构页
│   └── reports.py                  # PDF 报告导出
│
├── landing/
│   ├── landing.html                # 着陆页（粒子 + GSAP 5 屏滚动）
│   └── js/
│       ├── gsap.min.js             # GSAP 动画库
│       └── ScrollTrigger.min.js    # 滚动触发插件
│
├── tests/
│   ├── test_cache.py               # 缓存测试
│   ├── test_data_service.py        # 数据服务测试
│   ├── test_descriptors.py         # 统计描述测试
│   ├── test_detectors.py           # 异常检测测试
│   ├── test_fetcher.py             # 数据获取器测试
│   ├── test_forecasters.py         # 预测测试
│   ├── test_freshness.py           # 时效性测试
│   ├── test_validators.py          # 校验测试
│   ├── test_var.py                 # VAR 模型测试
│   ├── test_causality.py           # 格兰杰因果测试
│   ├── test_phase8.py              # Phase 8 集成测试
│   └── test_data_file.py           # 数据文件测试
│
├── docs/
│   ├── MacroVision-Plan.md         # 项目计划
│   ├── known-issues.md             # 已知问题
│   └── handoff-*.md                # 各阶段交接文档
│
├── reports/                        # PDF 导出目录
└── logs/                           # 日志目录
```

---

## 三、技术栈

| 层次 | 技术 | 版本 |
|------|------|------|
| 语言 | Python | 3.14 |
| Web 框架 | Dash (Plotly) | 4.2.0 |
| 可视化 | Plotly | 6.8.0 |
| 时序预测 | Prophet | 1.3.0 |
| 计量分析 | statsmodels | — |
| 数据缓存 | SQLite (SQLAlchemy) | — |
| 数据源 | AKShare | — |
| 日志 | loguru | — |
| 动画 | GSAP + ScrollTrigger | 3.12 |
| 粒子 | Canvas 2D | 原生 |
| 工程化 | pre-commit + GitHub Actions | — |
| 报告导出 | fpdf2 | — |

---

## 四、16 个经济指标

| 指标 | ID | 分类 | 来源 | 频率 | 最新 |
|------|-----|------|------|------|------|
| 居民消费价格指数 | cpi | 价格类 | 国家统计局 | 月 | 2026-05 |
| 工业生产者出厂价格指数 | ppi | 价格类 | 国家统计局 | 月 | 2026-05 |
| 制造业采购经理指数 | pmi | 实体类 | 国家统计局 | 月 | 2026-05 |
| 国内生产总值 | gdp | 实体类 | 国家统计局 | 季 | 2025-07 |
| 广义货币供应量 | m2 | 货币类 | 中国人民银行 | 月 | 2026-05 |
| 社会消费品零售总额 | retail_sales | 消费类 | 国家统计局 | 月 | 2026-05 |
| 固定资产投资 | fai | 投资类 | CSV 回退 | 月 | 2025-05 |
| 进出口总额 | trade | 贸易类 | 海关总署 | 月 | 2025-08 |
| 工业增加值 | iav | 实体类 | 国家统计局 | 月 | 2025-08 |
| 城镇调查失业率 | unemployment | 就业类 | CSV 回退 | 月 | 2025-05 |
| LPR 1年期 | lpr_1y | 货币类 | 中国人民银行 | 月 | 2026-05 |
| LPR 5年期 | lpr_5y | 货币类 | 中国人民银行 | 月 | 2026-05 |
| 美元兑人民币汇率 | usdcny | 货币类 | 中国外汇交易中心 | 日 | 2026-06-18 |
| 房地产销售价格指数 | real_estate | 其他 | 国家统计局 | 月 | 2025-12 |
| 汽车月销量 | auto_sales | 其他 | CSV 回退 | 月 | 2025-05 |
| 全社会用电量 | electricity | 实体类 | 国家能源局 | 月 | 2026-04 |

---

## 五、8 个仪表盘页面

| 页面 | 路由 | 核心功能 |
|------|------|---------|
| 概览 | `/dashboard/` | KPI 卡片（16 指标按分类分组）+ 趋势图 + 统计面板 + 近期变动 + 政策事件 |
| 详情 | `/dashboard/detail` | 大图 + Prophet 预测 + 置信区间 + 7 项统计 + 指标解读 + PDF 导出 + 日期范围筛选 |
| 预测 | `/dashboard/forecast` | Prophet 趋势分解图 + 预测数值表 + 6/12/24 月周期选择 |
| 对比 | `/dashboard/compare` | 多指标叠加对比 + 相关性热力图 |
| 异常 | `/dashboard/anomaly` | 3σ/IQR 异常点标记 + 健康度评分矩阵 |
| 计量 | `/dashboard/econometric` | VAR 多指标联合预测 + 格兰杰因果检验 + 脉冲响应图 |
| 数据源 | `/dashboard/datasource` | 16 指标来源/频率/状态表 + 实时/CSV 图例 |
| 技术 | `/dashboard/techstack` | 技术栈卡片 + Sankey 数据流图 + 指标来源表 |

---

## 六、着陆页（landing/landing.html）

5 屏全屏滚动介绍页：

| 屏 | 内容 | 动画 |
|----|------|------|
| 1 | Canvas 500 粒子 + MacroVision 标题 + 按钮 | 粒子贯穿全屏，颜色随滚动变化 |
| 2 | 数据采集介绍 + 3 张数据源卡片 | 卡片从右滑入 |
| 3 | 智能分析介绍 + 4 个技术标签 | 标签缩放旋转进入 |
| 4 | 可视化展示介绍 + 3 个统计数字 | 数字从 0 跳动到目标值 |
| 5 | CTA「进入仪表盘」按钮 | 按钮弹性缩放入场 |

技术实现：GSAP ScrollTrigger + `scroll-snap-type: y mandatory` + `scroller: '#scrollContainer'`

---

## 七、项目规范（AGENTS.md）

| 规则 | 内容 |
|------|------|
| 1. 报错处理 | 所有外部调用必须 try/except + loguru 日志 |
| 2. 日志 | loguru 全局，文件自动轮转 |
| 3. Git 提交 | 每完成一个功能即 commit，格式 `[PhaseN] 描述` |
| 4. 代码风格 | 每个 .py ≤ 200 行，函数 snake_case，类 PascalCase |
| 5. 变更审批 | 改变技术实现方式须先出计划等用户同意 |
| 6. 死循环处理 | 超过 3 分钟无进展主动报告 |

---

## 八、验收标准

### 功能性验收

| 编号 | 标准 | 验证方式 |
|------|------|---------|
| F1 | 着陆页粒子动效正常，5 屏滚动吸附 | 打开 `http://localhost:8050` 目测 |
| F2 | 进入仪表盘后 8 个页面均可正常访问 | 点击侧边栏所有页面 |
| F3 | 16 个 KPI 卡片正常显示最新数据 | 概览页查看 |
| F4 | 趋势图可切换指标，显示正常 | 概览页/详情页下拉切换 |
| F5 | Prophet 预测正常运行，可选择 6/12/24 月 | 预测中心切换周期 |
| F6 | VAR 模型可运行（选 CPI → M2） | 计量分析页操作 |
| F7 | 格兰杰因果检验可运行 | 计量分析页操作 |
| F8 | PDF 导出正常（含中文） | 详情页点击导出 |
| F9 | 数据源页显示 16 个指标状态 | 数据源页查看 |
| F10 | 政策事件显示在地图上 | 概览页/详情页查看 |

### 非功能性验收

| 编号 | 标准 | 验证方式 |
|------|------|---------|
| N1 | 启动时间 <3 秒 | `python app.py` |
| N2 | 页面切换有 0.3s 淡入动画 | 切换页面目测 |
| N3 | 所有下拉菜单/日期选择器为暗色主题 | 目测 |
| N4 | CSV 回退指标标注清晰 | 数据源页查看 |
| N5 | 控制台无 ERROR 日志 | F12 Console |

### 测试验收

| 项目 | 数量 | 状态 |
|------|------|------|
| Python 测试文件 | 12 个 | ✅ |
| 测试总行数 | ~800 行 | ✅ |
| 全部通过 | — | ✅ |

---

## 九、测试结果证据

### 运行全部测试

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
pytest tests/ -v
```

预期输出：全部测试通过（约 50+ 测试用例）

### 数据维护工具

```powershell
# 查看数据新鲜度报告
python -m data.auto_maintenance --report-only

# 一键执行全部维护任务
python -m data.auto_maintenance
```

### Git 提交记录

当前 41 个 commit，覆盖从项目初始化到最终完善的完整开发历程。

```
git log --oneline | wc -l    # 41 次提交
```

### 一键启动

```powershell
cd C:\Users\jjt\Desktop\复试项目\macrovision
python app.py
# 浏览器打开 http://127.0.0.1:8050
```

或双击桌面 `MacroVision.bat`。

---

## 十、已知问题（docs/known-issues.md）

| 问题 | 原因 |
|------|------|
| GDP/trade/IAV 数据过时 | AKShare 源未更新，无法解决 |
| 固投/失业率/汽车为 CSV 回退 | AKShare 无对应实时接口 |
| 财政政策事件需手动维护 | 无法从 API 自动检测 |
