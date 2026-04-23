# AI 模型使用指南

> **⚠️ 本文档专为 AI 大模型（Claude、GPT 等）编写，请在执行任何操作前仔细阅读**

---

## 一、项目核心逻辑

### 1.1 本项目做什么？

本项目是一个 **Python → Stata 的桥接工具**，核心功能：

```
用户/AI → Python 调用 → Stata 进程 → 执行命令 → 返回结果
```

### 1.2 关键组件

| 组件 | 文件 | 作用 |
|------|------|------|
| **StataRunner** | `stata_runner.py` | 管理 Stata 进程，执行代码 |
| **WorkflowExecutor** | `workflow_executor.py` | 编排多步骤流程 |
| **Templates** | `templates/*.do` | Stata 代码模板 |

### 1.3 执行方式

**本项目不是 MCP 工具**，而是 **直接 Python 调用**：

```python
# 正确方式：Python 直接调用
from stata_runner import StataRunner
runner = StataRunner()
runner.execute("sysuse auto, clear")

# 错误方式：通过 MCP 调用（本项目不支持）
# ❌ 不要尝试通过 MCP 工具调用 stata_run_code
```

---

## 二、调用流程（必须理解）

### 2.1 三层调用结构

```
┌─────────────────────────────────────────────────────────┐
│  第一层：StataRunner（单次执行）                           │
│  ─────────────────────────────────────────────────────── │
│  python stata_runner.py --execute "代码"                 │
│  python stata_runner.py --template 模板名 --params JSON  │
│  python stata_runner.py --test                           │
└─────────────────────────────────────────────────────────┘
          ↓
┌─────────────────────────────────────────────────────────┐
│  第二层：WorkflowExecutor（多步骤编排）                     │
│  ─────────────────────────────────────────────────────── │
│  python workflow_executor.py --design 研究类型           │
│  python workflow_executor.py --run-module 单个模块       │
│  python workflow_executor.py --export-do                 │
└─────────────────────────────────────────────────────────┘
          ↓
┌─────────────────────────────────────────────────────────┐
│  第三层：Templates（代码模板）                             │
│  ─────────────────────────────────────────────────────── │
│  templates/00_data_audit.do                              │
│  templates/02_baseline.do                                │
│  templates/06_did.do                                     │
│  ...                                                     │
└─────────────────────────────────────────────────────────┘
```

### 2.2 执行流程图

```
开始
  │
  ├─→ 1. 配置检查
  │      └─→ 确认 stata_exe 路径正确
  │      └─→ 确认 Stata 进程可以启动
  │
  ├─→ 2. 选择研究设计类型
  │      └─→ panel / did / iv / heckman / psm / psm-did
  │      └─→ 自动确定模块组合
  │
  ├─→ 3. 准备参数
  │      └─→ y: 因变量
  │      └─→ x: 自变量
  │      └─→ controls: 控制变量
  │      └─→ panel_id, time_id, cluster
  │
  ├─→ 4. 执行 workflow
  │      ├─→ 00_data_audit（数据审计）
  │      ├─→ 01_variable_prep（变量整理）
  │      ├─→ 02_baseline（基准回归）
  │      ├─→ 03_robustness（稳健性检验）
  │      ├─→ ...（按设计类型）
  │      └─→ 每步：加载模板 → 替换占位符 → 执行 → 记录结果
  │
  ├─→ 5. 检查结果
  │      └─→ 成功模块数 / 失败模块数
  │      └─→ 查看 specification_registry.csv
  │
  ├─→ 6. 导出传统 do 文件（可选）
  │      └─→ --export-do
  │      └─→ 输出：final_analysis_YYYYMMDD.do
  │      └─→ 特点：无宏、无循环、变量写死
  │
结束
```

---

## 三、AI 模型操作规则

### 3.1 调用前必须检查

```
检查项                    方法
────────────────────────────────────────────────
Stata 路径配置            Read config/stata_workflow_config.json
Stata 连接测试            Bash python stata_runner.py --test
模板文件存在              Glob templates/*.do
参数完整性                确认 y, x, controls, panel_id, time_id
```

### 3.2 调用命令格式

**执行单次代码：**
```bash
python "完整路径/stata_runner.py" --execute "Stata代码"
```

**执行模板：**
```bash
python "完整路径/stata_runner.py" --template 模板名 --params '{"y":"变量名",...}'
```

**执行完整 workflow：**
```bash
python "完整路径/workflow_executor.py" --design 研究类型 --params '{"y":"变量名",...}'
```

**导出传统 do 文件：**
```bash
python "完整路径/workflow_executor.py" --export-do
```

### 3.3 参数 JSON 格式

```json
{
  "y": "roa",                     // 因变量（必填）
  "x": "Digital_transformationA", // 自变量（必填）
  "controls": "size age cash",    // 控制变量（推荐）
  "panel_id": "code",             // 面板ID（默认 code）
  "time_id": "year",              // 时间ID（默认 year）
  "cluster": "code",              // 聚类层级（默认 code）
  "fe_vars": "Sicda",             // 行业固定效应变量
  "ROOT": "D:/project",           // 项目根目录
  "DATA": "data/main.dta",        // 数据文件路径
  "output_dir": "./output/"       // 输出目录
}
```

---

## 四、常见任务示例

### 4.1 任务：快速测试 Stata 连接

```
用户说：测试一下 Stata 能不能用

AI 操作：
1. 执行 Bash 命令
   python "scripts/stata_runner.py" --test
   
2. 检查输出
   - success: True → 连接正常
   - success: False → 检查配置路径
```

### 4.2 任务：执行一次回归

```
用户说：用 auto 数据跑一个回归

AI 操作：
python scripts/stata_runner.py --execute "sysuse auto, clear\nregress price mpg weight"
```

### 4.3 任务：执行完整分析

```
用户说：帮我做一套面板回归分析，Y是roa，X是digt

AI 操作：
1. 确认参数
   y=roa, x=digt, controls=?, panel_id=code, time_id=year
   
2. 执行 workflow
   python scripts/workflow_executor.py --design panel \
     --params '{"y":"roa","x":"digt","controls":"size age","panel_id":"code","time_id":"year"}'
   
3. 检查结果
   - 成功模块数
   - 查看 output/baseline_results.rtf
   
4. 导出（可选）
   python scripts/workflow_executor.py --export-do
```

### 4.4 任务：导出审稿用的 do 文件

```
用户说：导出一个可以提交审稿的 do 文件

AI 操作：
python scripts/workflow_executor.py --export-do ./submission/final_analysis.do

输出：
- final_analysis.do（传统风格）
- analysis_parameters.txt（参数说明）
```

---

## 五、错误处理

### 5.1 常见错误及处理

| 错误 | 原因 | 处理 |
|------|------|------|
| Stata 无法启动 | stata_exe 路径错误 | 修改 config 文件 |
| 命令超时 | 命令执行时间过长 | 增加 timeout 参数 |
| 模板不存在 | 模板文件缺失 | 检查 templates 目录 |
| 占位符未替换 | 参数不完整 | 补充必需参数 |
| r(601) 错误 | Stata 语法错误 | 检查代码语法 |

### 5.2 会话状态检查

```bash
python scripts/stata_runner.py --status
```

返回：
```json
{
  "has_session": true,
  "is_alive": true,
  "pid": 12345,
  "session_id": "abc123"
}
```

### 5.3 会话重置

```bash
python scripts/stata_runner.py --reset
```

---

## 六、重要约束

### 6.1 必须遵守

1. **先测试再执行**：每次调用前先 `--test` 确认连接
2. **完整路径**：使用绝对路径调用 Python 脚本
3. **参数完整**：至少提供 y, x, panel_id, time_id
4. **检查输出**：每次执行后检查 success 字段
5. **记录结果**：导出时同时保存参数说明文件

### 6.2 禁止操作

1. ❌ 不要通过 MCP 工具调用（本项目不支持）
2. ❌ 不要在模板中添加复杂宏或循环
3. ❌ 不要跳过数据审计模块
4. ❌ 不要混写 baseline/robustness/exploratory

---

## 七、模块选择速查

```
用户关键词                      选择的设计类型
─────────────────────────────────────────────────
"面板""回归""相关性"            → panel
"政策冲击""试点""前后""DID"     → did
"工具变量""内生性""2SLS"        → iv
"样本选择""偏误""Heckman"       → heckman
"匹配""倾向得分""PSM"           → psm
"PSM-DID""匹配+差分"            → psm-did
```

---

## 八、输出文件解读

### 8.1 执行结果结构

```python
{
  "success": True/False,       # 是否成功
  "output": "Stata输出文本",   # 完整输出
  "error": "错误信息",         # 错误描述（如有）
  "elapsed_seconds": 0.5,      # 执行耗时
  "exit_code": 0               # 退出码
}
```

### 8.2 导出的传统 do 文件结构

```stata
* 文件头（日期、研究设计、参数）
* 参数说明（y, x, controls, panel_id...）

* 模块1：数据审计
  use "路径/数据.dta", clear
  ...

* 模块2：基准回归
  reghdfe y x controls, absorb(fe) vce(cluster)
  ...

* 模块3：稳健性检验
  ...

* 文件尾（完成模块列表）
```

---

## 九、AI 模型自检清单

执行任何操作前，请确认：

```
□ 已阅读本文档（AI_GUIDE.md）
□ 已确认 Stata 路径配置正确
□ 已测试 Stata 连接成功
□ 已准备好完整参数（y, x, controls, panel_id, time_id）
□ 已确定研究设计类型
□ 已了解模块组合顺序
□ 已知晓如何导出传统 do 文件
```

---

**阅读完毕后，您可以开始执行 WORKFLOW.md 中的具体流程。**