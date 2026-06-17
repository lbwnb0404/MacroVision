# Handoff — Phase 1 数据管道搭建完成

**日期**：2025-06-17
**分支**：main
**最后 commit**：（待提交）

## 当前状态

Phase 1（项目脚手架 + 数据管道）全部 6 项任务已完成。

### 已完成

| 任务 | 文件 | 状态 |
|------|------|------|
| 1. indicators.yaml | `config/indicators.yaml` | 10 个指标 |
| 2. Dash 骨架 | `app.py` + `dashboard/assets/global.css` | 5 页路由 + 暗色主题 |
| 3. BaseFetcher | `data/fetchers/base_fetcher.py` | 抽象基类 + 标准化 |
| 4. CSVFetcher | `data/fetchers/csv_fetcher.py` | CSV 文件读取 |
| 5. 示例数据 | `data/csv/*.csv` | 10 个指标各 36/12 行 |
| 6. data_service | `data/data_service.py` | 统一接口 + 缓存 |
| 7. 测试 | `tests/test_fetcher.py` + `tests/test_data_service.py` | 18 个测试全部通过 |

### 文件清单

```
macrovision/
├── app.py                          # Dash 入口 (199行)
├── config/
│   └── indicators.yaml             # 10 个核心经济指标
├── data/
│   ├── __init__.py
│   ├── data_service.py             # 统一数据接口 (71行)
│   ├── csv/                        # 示例数据
│   │   ├── cpi.csv / ppi.csv / pmi.csv / gdp.csv / m2.csv
│   │   ├── retail_sales.csv / fai.csv / trade.csv / iav.csv / unemployment.csv
│   └── fetchers/
│       ├── __init__.py
│       ├── base_fetcher.py         # 抽象基类 (55行)
│       └── csv_fetcher.py          # CSV 实现 (31行)
├── dashboard/
│   └── assets/
│       └── global.css              # 暗色 Bloomberg 主题
├── tests/
│   ├── __init__.py
│   ├── test_fetcher.py             # 11 个测试
│   └── test_data_service.py        # 7 个测试
├── docs/
│   ├── MacroVision-Plan.md
│   ├── handoff-001-init.md
│   └── handoff-002-phase1.md       # ← 本文
└── AGENTS.md / requirements.txt / .gitignore
```

### 测试结果

```
18 passed in 0.54s
```

## 验证方式

```powershell
# 启动仪表盘
python app.py

# 运行所有测试
pytest tests/ -v
```

## 下一步（Phase 2 — 分析引擎）

1. 统计描述模块（均值/方差/滚动窗口/环比/同比/相关性矩阵）
2. Prophet 预测（自动频率检测 + 中国春节效应 + 未来 6 月预测）
3. 异常检测（3σ + IQR 双方法）
4. CLI 验证：`python cli.py predict CPI`
5. 单元测试：每个模块 2-3 个测试
