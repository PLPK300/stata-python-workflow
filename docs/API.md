# Python API 说明

> **本文档说明所有 Python 类和方法的接口**

---

## 模块概述

| 模块 | 主要类/函数 | 用途 |
|------|-------------|------|
| `stata_runner.py` | `StataRunner` | Stata 执行封装 |
| `workflow_executor.py` | `WorkflowExecutor` | 多步骤流程编排 |
| `template_generator.py` | `generate_do_file()` | 模板生成 |

---

## stata_runner.py

### StataRunner 类

```python
from stata_runner import StataRunner

runner = StataRunner(config_path=None)
```

#### 初始化参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `config_path` | str | None | 配置文件路径，默认读取 `~/.claude/stata_workflow_config.json` |

#### 方法列表

| 方法 | 返回值 | 说明 |
|------|--------|------|
| `execute(code, timeout)` | dict | 执行 Stata 代码 |
| `execute_file(file_path, timeout)` | dict | 执行 .do 文件 |
| `execute_template(template_name, params, timeout)` | dict | 执行模板 |
| `get_session_status()` | dict | 返回会话状态 |
| `reset()` | None | 重置会话 |

#### execute() 方法

```python
result = runner.execute(code, timeout=120)
```

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `code` | str | 必填 | Stata 代码（支持多行） |
| `timeout` | int | 120 | 超时秒数 |

**返回值结构：**

```python
{
    "success": True,              # bool: 是否成功
    "output": "Stata输出文本",    # str: 完整输出
    "error": "",                  # str: 错误信息
    "exit_code": 0,               # int: 退出码（0成功，-1失败）
    "elapsed_seconds": 0.5        # float: 执行耗时
}
```

#### execute_file() 方法

```python
result = runner.execute_file(file_path, timeout=300)
```

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `file_path` | str | 必填 | .do 文件绝对路径 |
| `timeout` | int | 300 | 超时秒数 |

#### execute_template() 方法

```python
result = runner.execute_template(template_name, params, timeout=300)
```

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `template_name` | str | 必填 | 模板名称（如 `02_baseline`） |
| `params` | dict | 必填 | 参数字典 |
| `timeout` | int | 300 | 超时秒数 |

#### get_session_status() 方法

```python
status = runner.get_session_status()
```

**返回值结构：**

```python
{
    "has_session": True,
    "is_alive": True,
    "pid": 12345,
    "session_id": "abc123",
    "last_activity": "2026-04-23T10:00:00"
}
```

---

## workflow_executor.py

### WorkflowExecutor 类

```python
from workflow_executor import WorkflowExecutor

executor = WorkflowExecutor(project_dir=None, config_path=None)
```

#### 初始化参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `project_dir` | str | 当前目录 | 项目目录 |
| `config_path` | str | None | 配置文件路径 |

#### 方法列表

| 方法 | 返回值 | 说明 |
|------|--------|------|
| `run_workflow(design_type, params, stop_on_error)` | dict | 执行完整 workflow |
| `run_module(module_name, params)` | tuple | 执行单个模块 |
| `export_final_do(output_file, include_header)` | str | 导出传统 do 文件 |
| `get_progress()` | dict | 返回执行进度 |
| `rollback(module_name)` | None | 回退到指定模块 |
| `select_modules(design_type)` | list | 返回模块列表 |

#### run_workflow() 方法

```python
result = executor.run_workflow(design_type, params, stop_on_error=True)
```

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `design_type` | str | 必填 | 研究设计类型 |
| `params` | dict | 必填 | 参数字典 |
| `stop_on_error` | bool | True | 是否在失败时停止 |

**返回值结构：**

```python
{
    "success": True,
    "completed": ["00_data_audit", "02_baseline", ...],
    "failed": [],
    "results": {
        "00_data_audit": {"success": True, ...},
        "02_baseline": {"success": True, ...},
        ...
    }
}
```

#### run_module() 方法

```python
result, executed_code = executor.run_module(module_name, params)
```

| 参数 | 类型 | 说明 |
|------|------|------|
| `module_name` | str | 模块名称（如 `02_baseline`） |
| `params` | dict | 参数字典 |

**返回值：**
- `result`: 执行结果字典
- `executed_code`: 实际执行的代码（已替换占位符）

#### export_final_do() 方法

```python
output_path = executor.export_final_do(output_file=None, include_header=True)
```

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `output_file` | str | None | 输出路径，默认 `output/final_analysis_YYYYMMDD.do` |
| `include_header` | bool | True | 是否包含文件头 |

**返回值：**
- 导出的文件路径

---

## template_generator.py

### 函数列表

#### generate_do_file()

```python
content = generate_do_file(template_name, params, output_path=None)
```

| 参数 | 类型 | 说明 |
|------|------|------|
| `template_name` | str | 模板名称 |
| `params` | dict | 参数字典 |
| `output_path` | str | 输出路径（可选） |

**返回值：**
- 生成的 do 文件内容

#### validate_params()

```python
validate_params(params, required_fields)
```

| 参数 | 类型 | 说明 |
|------|------|------|
| `params` | dict | 参数字典 |
| `required_fields` | list | 必填字段列表 |

**异常：**
- `ValueError`: 如果缺少必填参数

#### list_templates()

```python
list_templates()
```

打印所有可用模板。

#### get_template_info()

```python
info = get_template_info(template_name)
```

**返回值结构：**

```python
{
    "name": "02_baseline",
    "placeholders": ["y", "x", "controls", "panel_id", ...],
    "lines": 50
}
```

---

## 配置文件结构

### 全局配置：stata_workflow_config.json

```json
{
  "stata_exe": "C:/Program Files/Stata17/StataMP-64.exe",
  "stata_cli_mcp_path": "./scripts/stata_cli_mcp.py",
  "default_output_dir": "./output/",
  "default_log_dir": "./logs/",
  "default_temp_dir": "./temp/",
  "default_panel_id": "code",
  "default_time_id": "year",
  "default_cluster": "code",
  "default_fe": ["year", "Sicda"],
  "session_idle_timeout": 3600,
  "command_timeout": 120,
  "file_timeout": 300,
  "templates_dir": null,
  "last_session_pid": null,
  "version": "1.0.0"
}
```

### 项目配置：project_config.json

```json
{
  "project_name": "my_project",
  "data_path": "./data/main.dta",
  "y": null,
  "x": null,
  "controls": [],
  "panel_id": "code",
  "time_id": "year",
  "cluster": "code",
  "fixed_effects": ["year"],
  "output_dir": "./output/",
  "log_dir": "./logs/",
  "design_type": "panel",
  "exclude_st": true,
  "exclude_financial": true,
  "winsor_pct": [1, 99],
  "custom_templates": [],
  "notes": ""
}
```

---

## 模板占位符

### 占位符格式

模板使用两种格式：

1. `${VAR}` - Python 替换格式
2. `$VAR` - Stata 全局宏格式（也会被替换）

### 占位符列表

| 占位符 | 说明 | 示例值 |
|--------|------|--------|
| `${ROOT}` | 项目根目录 | `D:/project` |
| `${DATA}` | 数据文件名 | `main.dta` |
| `${y}` | 因变量 | `roa` |
| `${x}` | 自变量 | `Digital_transformationA` |
| `${controls}` | 控制变量 | `size age cash` |
| `${panel_id}` | 面板 ID | `code` |
| `${time_id}` | 时间 ID | `year` |
| `${cluster}` | 聚类层级 | `code` |
| `${fe_vars}` | 行业 FE | `Sicda` |
| `${output_dir}` | 输出目录 | `./output/` |
| `${log_dir}` | 日志目录 | `./logs/` |

---

## CLI 命令参考

### stata_runner.py CLI

```bash
# 测试连接
python stata_runner.py --test

# 执行代码
python stata_runner.py --execute "sysuse auto, clear"

# 执行 .do 文件
python stata_runner.py --file path/to/file.do

# 执行模板
python stata_runner.py --template 02_baseline --params '{"y":"price"}'

# 查看状态
python stata_runner.py --status

# 重置会话
python stata_runner.py --reset
```

### workflow_executor.py CLI

```bash
# 列出模块
python workflow_executor.py --list-modules

# 执行 workflow
python workflow_executor.py --design panel --params '{"y":"roa"}'

# 执行单个模块
python workflow_executor.py --run-module 02_baseline --params '{"y":"roa"}'

# 查看进度
python workflow_executor.py --progress

# 导出
python workflow_executor.py --export-do

# 回退
python workflow_executor.py --rollback 02_baseline
```