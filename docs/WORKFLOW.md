# 完整调用流程

> **本文档详细说明从开始到结束的完整调用流程**

---

## 流程总览

```
┌──────────────────────────────────────────────────────────────────┐
│                        完整 WORKFLOW                               │
├──────────────────────────────────────────────────────────────────┤
│                                                                    │
│  Phase 1: 环境准备                                                 │
│    ├─ 1.1 检查 Stata 安装                                          │
│    ├─ 1.2 配置路径                                                 │
│    └─ 1.3 测试连接                                                 │
│                                                                    │
│  Phase 2: 参数准备                                                 │
│    ├─ 2.1 确定研究设计类型                                          │
│    ├─ 2.2 准备变量参数                                              │
│    └─ 2.3 准备路径参数                                              │
│                                                                    │
│  Phase 3: 执行 Workflow                                            │
│    ├─ 3.1 数据审计                                                 │
│    ├─ 3.2 变量整理                                                 │
│    ├─ 3.3 基准回归                                                 │
│    ├─ 3.4 稳健性检验                                               │
│    ├─ 3.5 机制检验（可选）                                          │
│    ├─ 3.6 异质性分析（可选）                                        │
│    └─ 3.7 扩展模块（按设计类型）                                    │
│                                                                    │
│  Phase 4: 结果处理                                                 │
│    ├─ 4.1 检查执行结果                                              │
│    ├─ 4.2 查看回归表格                                              │
│    └─ 4.3 记录到注册表                                              │
│                                                                    │
│  Phase 5: 导出交付                                                 │
│    ├─ 5.1 导出传统 do 文件                                          │
│    ├─ 5.2 导出参数说明                                              │
│    └─ 5.3 整理输出目录                                              │
│                                                                    │
└──────────────────────────────────────────────────────────────────┘
```

---

## Phase 1: 环境准备

### 1.1 检查 Stata 安装

```bash
# Windows：检查 Stata 可执行文件
ls "C:/Program Files/Stata17/StataMP-64.exe"
```

确认文件存在，否则需要修改配置文件中的路径。

### 1.2 配置路径

编辑 `config/stata_workflow_config.json`：

```json
{
  "stata_exe": "C:/Program Files/Stata17/StataMP-64.exe",
  "stata_cli_mcp_path": "./scripts/stata_cli_mcp.py",
  "default_output_dir": "./output/",
  "default_log_dir": "./logs/",
  "command_timeout": 120,
  "file_timeout": 300
}
```

**关键配置项说明：**

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `stata_exe` | Stata 可执行文件路径 | `C:/Program Files/Stata17/StataMP-64.exe` |
| `command_timeout` | 单次命令超时（秒） | 120 |
| `file_timeout` | .do 文件执行超时（秒） | 300 |

### 1.3 测试连接

```bash
python scripts/stata_runner.py --test
```

**预期输出：**
```
测试 Stata 连接...
成功: True
耗时: 0.4s
输出:
  ... (Stata 回归结果)
```

**如果失败：**
- 检查 `stata_exe` 路径是否正确
- 检查是否有 Stata 许可证
- 检查 Python 环境

---

## Phase 2: 参数准备

### 2.1 确定研究设计类型

| 设计类型 | 适用场景 | 模块组合 |
|----------|----------|----------|
| `panel` | 普通面板回归，无明确政策冲击 | 00→01→02→03→04→05 |
| `did` | 政策冲击研究，准自然实验 | 00→01→06→08→11→12→03→04→05 |
| `iv` | 内生性问题，有工具变量 | 00→01→02→09→03→04→05 |
| `heckman` | 样本选择偏误问题 | 00→01→02→10→03 |
| `psm` | 处理组与对照组不平衡 | 00→01→07→02→03 |
| `psm-did` | PSM + DID 组合 | 00→01→07→06→08→12 |

### 2.2 准备变量参数

**必填参数：**

| 参数 | 说明 | 示例 |
|------|------|------|
| `y` | 因变量 | `roa` |
| `x` | 自变量（核心解释变量） | `Digital_transformationA` |

**推荐参数：**

| 参数 | 说明 | 示例 |
|------|------|------|
| `controls` | 控制变量列表 | `size age cash tang top1` |
| `panel_id` | 面板个体 ID 变量 | `code` |
| `time_id` | 时间 ID 变量 | `year` |
| `cluster` | 聚类层级变量 | `code` |

**可选参数：**

| 参数 | 说明 | 示例 |
|------|------|------|
| `fe_vars` | 行业/地区固定效应变量 | `Sicda` |
| `province_fe` | 省份固定效应变量 | `PROVINCECODE_13` |
| `treat` | DID 处理组变量 | `digt > 0` |
| `post` | DID 政策时点 | `year >= 2018` |

### 2.3 准备路径参数

| 参数 | 说明 | 示例 |
|------|------|------|
| `ROOT` | 项目根目录 | `D:/project/my_paper` |
| `DATA` | 数据文件路径 | `data/analysis_data.dta` |
| `output_dir` | 输出目录 | `./output/` |

### 2.4 参数 JSON 示例

```json
{
  "y": "roa",
  "x": "Digital_transformationA",
  "controls": "size age cash tang top1 govcon1",
  "panel_id": "code",
  "time_id": "year",
  "cluster": "code",
  "fe_vars": "Sicda",
  "ROOT": "D:/project/my_paper",
  "DATA": "data/analysis_panel.dta",
  "output_dir": "./output/"
}
```

---

## Phase 3: 执行 Workflow

### 3.1 执行命令

```bash
python scripts/workflow_executor.py \
  --design panel \
  --params '{"y":"roa","x":"Digital_transformationA","controls":"size age cash tang top1","panel_id":"code","time_id":"year","cluster":"code","fe_vars":"Sicda"}'
```

### 3.2 执行过程

执行时会按顺序输出：

```
[1/6] 执行模块: 00_data_audit
  ✓ 完成 (2.3s)

[2/6] 执行模块: 01_variable_prep
  ✓ 完成 (5.1s)

[3/6] 执行模块: 02_baseline
  ✓ 完成 (12.5s)

[4/6] 执行模块: 03_robustness
  ✓ 完成 (8.2s)

[5/6] 执行模块: 04_mechanism
  ✓ 完成 (6.1s)

[6/6] 执行模块: 05_heterogeneity
  ✓ 完成 (7.8s)

Workflow 完成!
  成功模块: ['00_data_audit', '01_variable_prep', '02_baseline', '03_robustness', '04_mechanism', '05_heterogeneity']
  失败模块: []
```

### 3.3 各模块详细说明

#### 模块 00：数据审计

**目的：** 了解数据基本结构，检查样本量、缺失值、面板结构

**主要操作：**
- `count` 统计样本量
- `describe` 查看变量列表
- `summarize` 查看变量摘要
- `misstable summarize` 检查缺失值
- `duplicates report` 检查重复观测

**输出：**
- `logs/data_audit.log`

#### 模块 01：变量整理

**目的：** 完成数据清洗、变量构造、缩尾处理

**主要操作：**
- 样本筛选（剔除金融业、ST 企业）
- 缩尾处理（1% 和 99%）
- 变量构造（生成新变量）
- 面板设置 `xtset`

**输出：**
- `output/analysis_prepared.dta`

#### 模块 02：基准回归

**目的：** 估计核心模型，输出 baseline 结果

**主要操作：**
- 模型1：仅核心变量 + 年份 FE
- 模型2：加入控制变量 + 行业 FE
- 模型3-4：替代因变量
- 模型5-6：双向固定效应

**输出：**
- `output/baseline_results.rtf`

#### 模块 03：稳健性检验

**目的：** 检验结果稳健性

**主要操作：**
- R1：替代自变量
- R2：替代因变量
- R3：双向固定效应
- R4：替代聚类方式
- R5：加入更多 FE

**输出：**
- `output/robustness_results.rtf`

#### 模块 04：机制检验

**目的：** 检验中介机制

**主要操作：**
- 检验中介变量（如 TFP、研发投入、ESG）

**输出：**
- `output/mechanism_results.rtf`

#### 模块 05：异质性分析

**目的：** 分析效应的异质性

**主要操作：**
- 分组回归（国企/非国企、大企业/小企业）
- 交互项检验

**输出：**
- `output/heterogeneity_results.rtf`

### 3.4 DID 相关模块

如果选择 `did` 设计类型，额外执行：

| 模块 | 说明 |
|------|------|
| `06_did` | DID 基础回归 |
| `08_parallel_trend` | 平行趋势检验 |
| `11_event_study` | 事件研究（动态效应） |
| `12_placebo` | 安慰剂检验 |

---

## Phase 4: 结果处理

### 4.1 检查执行结果

```bash
python scripts/workflow_executor.py --progress
```

输出：
```json
{
  "design": "panel",
  "completed_steps": ["00_data_audit", "01_variable_prep", ...],
  "failed_steps": [],
  "start_time": "2026-04-23T10:00:00",
  "end_time": "2026-04-23T10:05:00"
}
```

### 4.2 查看回归表格

表格文件位于 `output/` 目录：

| 文件 | 内容 |
|------|------|
| `baseline_results.rtf` | 基准回归结果 |
| `robustness_results.rtf` | 稳健性检验结果 |
| `mechanism_results.rtf` | 机制检验结果 |
| `heterogeneity_results.rtf` | 异质性分析结果 |

### 4.3 模型注册表

`logs/specification_registry.csv` 记录所有模型：

| 字段 | 说明 |
|------|------|
| `timestamp` | 执行时间 |
| `module` | 模块名称 |
| `design` | 研究设计类型 |
| `y` | 因变量 |
| `x` | 自变量 |
| `controls` | 控制变量 |
| `result_type` | baseline/robustness/exploratory |
| `success` | 是否成功 |

---

## Phase 5: 导出交付

### 5.1 导出传统 do 文件

```bash
python scripts/workflow_executor.py --export-do
```

或指定输出路径：

```bash
python scripts/workflow_executor.py --export-do ./submission/final_analysis.do
```

### 5.2 导出文件结构

**主文件：`final_analysis_YYYYMMDD.do`**

```stata
* ============================================================
* 实证分析最终代码 - 传统风格
* 生成日期: 2026-04-23
* 研究设计: panel
* ============================================================

set more off, permanently
clear all

* --- 参数设定 ---
* 因变量(Y): roa
* 自变量(X): Digital_transformationA
* ...

* ============================================================
* 模块: 02_baseline
* ============================================================

use "D:/project/output/analysis_prepared.dta", clear

reghdfe roa Digital_transformationA, absorb(year) vce(cluster code)
estimates store m1

reghdfe roa Digital_transformationA size age cash tang top1, absorb(year Sicda) vce(cluster code)
estimates store m2

esttab m1 m2 using "D:/project/output/baseline_results.rtf", replace ...

* ============================================================
* 分析完成
* ============================================================
```

**参数说明：`analysis_parameters.txt`**

```
============================================================
实证分析参数说明
生成日期: 2026-04-23
============================================================

研究设计类型: panel

核心参数:
  - 因变量(Y): roa
  - 自变量(X): Digital_transformationA
  - 控制变量: size age cash tang top1
...
```

### 5.3 输出目录整理

最终输出目录结构：

```
output/
├── final_analysis_20260423.do    # 传统风格 do 文件
├── analysis_parameters.txt       # 参数说明
├── baseline_results.rtf          # 基准回归表
├── robustness_results.rtf        # 稳健性检验表
├── mechanism_results.rtf         # 机制检验表
├── heterogeneity_results.rtf     # 异质性分析表
├── analysis_prepared.dta         # 处理后的数据
└── workflow_progress.json        # 执行进度

logs/
├── specification_registry.csv    # 模型注册表
├── data_audit.log                # 数据审计日志
├── execution_20260423.log        # 执行日志
```

---

## 附录：单模块执行

如果只需要执行单个模块：

```bash
python scripts/workflow_executor.py \
  --run-module 02_baseline \
  --params '{"y":"roa","x":"digt","controls":"size age"}'
```

---

## 附录：回退操作

如果某个模块失败需要重试：

```bash
# 回退到指定模块，清除后续结果
python scripts/workflow_executor.py --rollback 02_baseline

# 重新执行
python scripts/workflow_executor.py --design panel --params '...'
```

---

## 附录：完整示例

```bash
# 1. 测试连接
python scripts/stata_runner.py --test

# 2. 执行面板分析
python scripts/workflow_executor.py \
  --design panel \
  --params '{"y":"roa","x":"Digital_transformationA","controls":"size age cash tang top1","panel_id":"code","time_id":"year","cluster":"code","fe_vars":"Sicda","ROOT":"D:/project/my_paper","DATA":"data/panel.dta"}'

# 3. 检查结果
python scripts/workflow_executor.py --progress

# 4. 导出交付
python scripts/workflow_executor.py --export-do ./submission/final.do

# 5. 查看输出
ls output/
cat output/analysis_parameters.txt
```