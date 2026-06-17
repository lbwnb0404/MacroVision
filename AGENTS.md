# MacroVision — 宏观经济智能仪表盘

Python + Plotly Dash 全链路宏观经济监测平台。从数据采集到可视化分析，暗色 Bloomberg 风格。

## 项目

- **技术栈**：Python 3.11+ / Plotly Dash / Prophet / pandas / loguru / SQLite
- **入口文件**：`app.py`（Dash 服务器入口）
- **数据策略**：Phase 1-4 内置 CSV 样例数据，Phase 5 切换 AKShare/FredAPI 实时接口

## 命令

```powershell
# 安装依赖
pip install -r requirements.txt

# 启动仪表盘（开发模式热重载）
python app.py

# 运行所有测试
pytest tests/ -v

# 运行单个模块测试
pytest tests/test_fetcher.py -v

# 代码覆盖率
pytest tests/ --cov=. --cov-report=term
```

## 架构

```
app.py                    # Dash 应用入口，注册页面路由
config/indicators.yaml    # 经济指标定义（名称/数据源/频率）
data/
  fetchers/               # BaseFetcher → CSVFetcher（Phase 1-4）→ AKShareFetcher（Phase 5）
  processors/             # 数据清洗、对齐、插值
  storage/                # SQLite 数据库
analytics/
  descriptors/            # 统计描述（均值/方差/环比/同比/滚动窗口/相关性）
  forecasters/            # Prophet 预测（自动频率检测 + 中国节假日 + 未来预测）
  detectors/              # 异常检测（3σ + IQR 双方法）
dashboard/
  assets/                 # 全局 CSS 暗色主题
  components/             # 复用组件（KPI 卡片、导航栏、状态指示器）
  pages/                  # 5 个页面（概览/详情/预测/对比/异常）
```

## 强制规范

### 1. 报错处理
- 所有外部调用（API、文件 IO、网络请求）必须 `try/except` + `loguru` 日志
- 日志格式：`时间戳 | 级别 | 文件:行号 | 消息`
- 同一错误连续出现 ≥3 次 → 暂停推进，在 `docs/known-issues.md` 记录，下次会话必须先修复

### 2. 日志（loguru）
- 全局 `from loguru import logger`
- 日志文件：`logs/macrovision_{YYYY-MM-DD}.log`，自动轮转
- 级别：TRACE=调试 / INFO=关键步骤 / WARNING=降级 / ERROR=需要处理

### 3. 沟通规范
- 代码注释用中文，简洁直白
- 给用户说明时：先讲原因 → 再给操作
- 每次只发一条 Powershell 命令，等用户报告结果再继续

### 4. Git 规范
- 每完成一个可运行的功能即 commit
- 格式：`[PhaseN] 简短描述`，例如 `[Phase1] 完成数据模板`
- 禁止 commit `.env`、`API key`、`.token`

### 5. 代码风格
- `.py` 文件不超过 200 行（超过就拆模块）
- 函数名：`snake_case`，类名：`PascalCase`
- 所有公开函数必须有 docstring（中文一句话）
- 引入顺序：标准库 → 第三方 → 项目内部

### 6. 变更审批
- 修复 bug 时如需改变技术实现方式（换库、替换技术栈、改变架构），必须先出计划给选项，等用户同意后再执行。原地修 bug（不改架构）不需要。

### 7. 卡住/死循环处理
- 单个操作执行超过 3 分钟无进展 → 主动报告：当前卡在哪一步、尝试了什么、需要用户做什么
- 超过 5 分钟未响应 → 用户可自行中断对话，重启后重新开始

## 注意事项

- 项目设计文档见 `docs/MacroVision-Plan.md`
- 已知问题和待修复见 `docs/known-issues.md`
