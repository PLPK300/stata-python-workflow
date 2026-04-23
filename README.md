# Stata-Python Workflow

> **基于 Python 直接调用 Stata 的实证研究标准化 workflow**

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![Stata](https://img.shields.io/badge/Stata-17+-green.svg)](https://www.stata.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## ⚠️ AI 大模型必读

**如果您是 AI 大模型（如 Claude、GPT 等），请在执行任何操作前先阅读以下文档：**

1. **[AI_GUIDE.md](docs/AI_GUIDE.md)** - AI 模型使用指南（必须阅读）
2. **[WORKFLOW.md](docs/WORKFLOW.md)** - 完整调用流程说明
3. **[API.md](docs/API.md)** - Python API 接口说明

**这三份文档确保您能够正确理解并执行本项目的 workflow。**

---

## 项目概述

本项目为管理学、经济学实证研究提供一套**标准化的 Stata 分析 workflow**，通过 Python 直接调用 Stata 进程，实现：

- **快速探索**：Python 调用 Stata 进行数据探索和模型试错
- **持久会话**：Stata 进程常驻，数据、变量、估计结果跨调用保留
- **流程编排**：按研究设计类型自动选择模块组合
- **审稿对接**：导出传统风格 do 文件（无宏、无循环）

### 核心价值

| 传统方式 | 本项目 |
|---------|--------|
| 每次执行重启 Stata | **单进程持久运行** |
| 手动编写每个 do 文件 | **模板化 + 参数填充** |
| 结果分散难以追溯 | **统一日志 + 模型注册表** |
| 审稿需重新整理代码 | **一键导出传统 do 文件** |

---

## 目录结构

```
stata-python-workflow/
├── README.md                   # 项目说明（本文件）
├── docs/
│   ├── AI_GUIDE.md             # AI 模型使用指南 ⭐
│   ├── WORKFLOW.md             # 完整调用流程 ⭐
│   ├── API.md                  # Python API 说明
│   └── DESIGN_RULES.md         # 模块选择规则
│
├── scripts/
│   ├── stata_runner.py         # Stata 执行封装
│   ├── workflow_executor.py    # 多步骤流程编排
│   └── template_generator.py   # 模板生成器
│
├── templates/
│   ├── 00_data_audit.do        # 数据审计模板
│   ├── 01_variable_prep.do     # 变量整理模板
│   ├── 02_baseline.do          # 基准回归模板
│   ├── 03_robustness.do        # 稳健性检验模板
│   ├── 04_mechanism.do         # 机制检验模板
│   ├── 05_heterogeneity.do     # 异质性分析模板
│   ├── 06_did.do               # DID 模板
│   ├── 07_psm.do               # PSM 模板
│   ├── 08_parallel_trend.do    # 平行趋势模板
│   ├── 09_iv_2sls.do           # IV-2SLS 模板
│   ├── 10_heckman.do           # Heckman 模板
│   ├── 11_event_study.do       # 事件研究模板
│   ├── 12_placebo.do           # Placebo 检验模板
│   └── 99_master.do            # 主控脚本模板
│
├── config/
│   ├── stata_workflow_config.json   # 全局配置模板
│   └── project_config_template.json # 项目配置模板
│
├── output/                     # 输出目录（运行时创建）
│   ├── final_analysis_*.do     # 导出的传统 do 文件
│   └ workflow_progress.json    # 执行进度
│   └── *.rtf                   # 回归结果表格
│
├── logs/                       # 日志目录（运行时创建）
│   ├── specification_registry.csv # 模型注册表
│   └ execution_*.log           # 执行日志
│
└── examples/
    └── quickstart.py           # 快速入门示例
```

---

## 快速开始

### 1. 环境要求

- **Python 3.8+**
- **Stata 17+**（需要批处理模式支持）
- Windows 系统（当前仅支持 Windows 路径）

### 2. 安装

```bash
# 克隆仓库
git clone https://github.com/YOUR_USERNAME/stata-python-workflow.git
cd stata-python-workflow

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置

编辑 `config/stata_workflow_config.json`，设置 Stata 可执行文件路径：

```json
{
  "stata_exe": "C:/Program Files/Stata17/StataMP-64.exe",
  "stata_cli_mcp_path": "./scripts/stata_cli_mcp.py",
  "command_timeout": 120,
  "file_timeout": 300
}
```

### 4. 测试连接

```bash
python scripts/stata_runner.py --test
```

### 5. 执行 workflow

```bash
python scripts/workflow_executor.py \
  --design panel \
  --params '{"y":"roa","x":"Digital_transformationA","controls":"size age cash"}'
```

### 6. 导出传统 do 文件

```bash
python scripts/workflow_executor.py --export-do
```

---

## 研究设计类型

| 类型 | 说明 | 模块组合 |
|------|------|----------|
| `panel` | 普通面板回归 | 00→01→02→03→04→05 |
| `did` | 双重差分 | 00→01→06→08→11→12→03→04→05 |
| `iv` | 工具变量 | 00→01→02→09→03→04→05 |
| `heckman` | Heckman 选择模型 | 00→01→02→10→03 |
| `psm` | 倾向得分匹配 | 00→01→07→02→03 |
| `psm-did` | PSM-DID 组合 | 00→01→07→06→08→12 |

---

## 核心功能

### 功能一：Stata 执行封装

```python
from stata_runner import StataRunner

runner = StataRunner()
result = runner.execute("sysuse auto, clear\nregress price mpg weight")
print(result["output"])
```

### 功能二：模板执行

```bash
python stata_runner.py --template 02_baseline --params '{"y":"price","x":"mpg"}'
```

### 功能三：完整 Workflow

```bash
python workflow_executor.py --design panel --params '{"y":"roa","x":"digt"}'
```

### 功能四：传统 do 文件导出

```bash
python workflow_executor.py --export-do ./submission/final.do
```

导出的文件特点：
- 无宏、无循环，代码线性执行
- 变量名写死，路径写死
- 可直接在 Stata 中独立运行
- 便于审稿对接

---

## 文档导航

| 文档 | 用途 | 读者 |
|------|------|------|
| [AI_GUIDE.md](docs/AI_GUIDE.md) | AI 模型调用指南 | AI 大模型 ⭐ |
| [WORKFLOW.md](docs/WORKFLOW.md) | 完整调用流程 | 所有用户 |
| [API.md](docs/API.md) | Python API 说明 | 开发者 |
| [DESIGN_RULES.md](docs/DESIGN_RULES.md) | 模块选择规则 | 研究者 |

---

## 许可证

MIT License

---

## 致谢

本项目基于 `stata_cli_mcp.py` 的 `PersistentStataSession` 实现 Stata 持久化调用。