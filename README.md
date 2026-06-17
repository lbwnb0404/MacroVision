# MacroVision — 宏观经济智能仪表盘

从数据采集到可视化分析的全链路宏观经济监测平台，暗色 Bloomberg 金融终端风格。

## 快速预览

```powershell
pip install -r requirements.txt
python app.py
# 浏览器打开 http://127.0.0.1:8050
```

## 功能

| 页面 | 功能 |
|------|------|
| 📊 概览 | KPI 卡片网格 + 主趋势图，一键切换指标 |
| 📈 指标详情 | 大图 + Prophet 预测线 + 80% 置信区间 + 统计信息 + PDF 导出 |
| 🔮 预测中心 | Prophet 分解四图（趋势/季节/周/残差）+ 预测数值表 |
| 📉 指标对比 | 多选叠加趋势图 + 相关性热力图 |
| ⚠️ 异常检测 | 3σ / IQR 双方法异常标注 + 全量指标健康度矩阵 |

## 技术栈

| 层 | 技术 |
|----|------|
| 可视化 | Plotly Dash 4.x |
| 预测 | Prophet (Facebook) |
| 数据处理 | pandas / numpy |
| 数据源 | Phase 1-4: CSV 示例数据, Phase 5: AKShare / FredAPI |
| 日志 | loguru |
| 存储 | SQLite (SQLAlchemy) |
| 定时 | APScheduler |
| 导出 | fpdf2 |

## 项目结构

```
macrovision/
├── app.py                          # Dash 应用入口
├── cli.py                          # CLI 验证命令
├── config/
│   └── indicators.yaml             # 10 个核心经济指标定义
├── data/
│   ├── data_service.py             # 统一数据接口（含缓存）
│   ├── scheduler.py                # APScheduler 定时刷新
│   ├── csv/                        # 示例数据（10 个指标）
│   └── fetchers/                   # BaseFetcher + CSVFetcher
├── analytics/
│   ├── descriptors.py              # 统计描述模块
│   ├── forecasters.py              # Prophet 预测（含中国节假日）
│   └── detectors.py                # 3σ + IQR 异常检测
├── dashboard/
│   ├── assets/global.css           # 暗色 Bloomberg 主题
│   ├── pages/                      # 5 个页面模块
│   │   ├── overview.py
│   │   ├── detail.py
│   │   ├── forecast.py
│   │   ├── compare.py
│   │   └── anomaly.py
│   └── reports.py                  # PDF 报告导出
├── tests/                          # 41 个测试
├── docs/                           # 设计文档 + Handoff
├── reports/                        # PDF 报告输出目录
└── logs/                           # 日志文件
```

## 安装

### 环境要求

- Python 3.11+
- Windows / Linux / macOS

### 步骤

```powershell
# 1. 克隆项目
cd C:\Users\jjt\Desktop\macrovision

# 2. 创建虚拟环境（推荐）
python -m venv venv
.\venv\Scripts\Activate

# 3. 安装依赖
pip install -r requirements.txt

# 4. 启动
python app.py
```

## CLI 使用

```powershell
python cli.py describe cpi     # 统计量 + 环比 + 同比
python cli.py predict  cpi     # Prophet 未来 6 月预测
python cli.py detect   cpi     # 3σ + IQR 异常检测
```

## 测试

```powershell
pytest tests/ -v                # 运行全部 41 个测试
pytest tests/test_fetcher.py -v # 单模块测试
pytest tests/ --cov=. --cov-report=term  # 覆盖率
```

## 开发阶段

| 阶段 | 状态 | 内容 |
|------|------|------|
| Phase 1 | ✅ 完成 | 项目脚手架 + 数据管道（indicators/CSV fetcher/data_service）|
| Phase 2 | ✅ 完成 | 分析引擎（统计描述/Prophet预测/异常检测/CLI）|
| Phase 3 | ✅ 完成 | 仪表盘 5 个 Bloomberg 风格页面 |
| **Phase 4** | **🔄 进行中** | 进阶功能（调度/PDF导出/文档） |
| Phase 5 | ⬜ 待开始 | Docker + 实时 API + 云部署 |

## 设计原则

- **暗色 Bloomberg 风格**：底色 `#0b0f19`，强调色 `#00d4aa`
- **模块化**：每个 `.py` 文件不超过 200 行
- **防御式编程**：所有外部调用均 `try/except` + loguru 日志
- **中文优先**：代码注释、文档、UI 标签均使用中文
