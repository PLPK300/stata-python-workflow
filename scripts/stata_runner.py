#!/usr/bin/env python3
"""
Stata Runner - Stata 执行封装层
==============================
基于 stata_cli_mcp.py 的 PersistentStataSession，提供：
- 全局配置管理
- 模板加载与占位符替换
- 会话状态持久化
- 错误处理与日志

用法：
    python stata_runner.py --test
    python stata_runner.py --execute "sysuse auto, clear"
    python stata_runner.py --template 02_baseline --params '{"y":"price","x":"mpg"}'
"""
import os
import sys
import json
import time
import argparse
import tempfile
import re
from pathlib import Path
from datetime import datetime

# ============================================================
# 配置管理
# ============================================================

DEFAULT_CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".claude", "stata_workflow_config.json")
SESSION_STATE_PATH = os.path.join(tempfile.gettempdir(), "stata_sessions", "session_state.json")

def load_config(config_path=None):
    """加载全局配置"""
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH

    if os.path.exists(config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            return json.load(f)
    else:
        # 返回默认配置
        return {
            "stata_exe": "C:/Program Files/Stata17/StataMP-64.exe",
            "stata_cli_mcp_path": None,
            "default_output_dir": "./output/",
            "default_log_dir": "./logs/",
            "default_panel_id": "code",
            "default_time_id": "year",
            "default_cluster": "code",
            "command_timeout": 120,
            "file_timeout": 300,
        }

def save_config(config, config_path=None):
    """保存全局配置"""
    if config_path is None:
        config_path = DEFAULT_CONFIG_PATH
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)

def load_session_state():
    """加载会话状态"""
    if os.path.exists(SESSION_STATE_PATH):
        with open(SESSION_STATE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"session_id": None, "pid": None, "last_activity": None}

def save_session_state(state):
    """保存会话状态"""
    os.makedirs(os.path.dirname(SESSION_STATE_PATH), exist_ok=True)
    with open(SESSION_STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)

# ============================================================
# Stata 会话管理
# ============================================================

def import_stata_session(config):
    """动态导入 PersistentStataSession"""
    stata_cli_mcp_path = config.get("stata_cli_mcp_path")

    if stata_cli_mcp_path and os.path.exists(stata_cli_mcp_path):
        # 从指定路径导入
        module_dir = os.path.dirname(stata_cli_mcp_path)
        sys.path.insert(0, module_dir)
        from stata_cli_mcp import PersistentStataSession
        return PersistentStataSession

    # 尝试从常见位置导入
    common_paths = [
        "D:/claudecodeworspace2/stata-cli-mcp/stata_cli_mcp.py",
        "D:/claudecodeworspace2/opencontex/stata-cli-mcp/stata_cli_mcp.py",
    ]

    for path in common_paths:
        if os.path.exists(path):
            module_dir = os.path.dirname(path)
            sys.path.insert(0, module_dir)
            from stata_cli_mcp import PersistentStataSession
            return PersistentStataSession

    raise ImportError("无法找到 stata_cli_mcp.py，请在配置中指定 stata_cli_mcp_path")

class StataRunner:
    """Stata 执行封装类"""

    _instance = None
    _session = None

    def __init__(self, config_path=None):
        self.config = load_config(config_path)
        self.session_state = load_session_state()
        self._session_class = None
        self._session = None
        self.log_dir = self.config.get("default_log_dir", "./logs/")
        os.makedirs(self.log_dir, exist_ok=True)

    def _get_session_class(self):
        """获取 Stata session 类"""
        if self._session_class is None:
            self._session_class = import_stata_session(self.config)
        return self._session_class

    def _create_session(self):
        """创建新的 Stata 会话"""
        SessionClass = self._get_session_class()
        session = SessionClass()
        # 更新状态
        self.session_state = {
            "session_id": session.session_id,
            "pid": session.proc.pid if session.proc else None,
            "last_activity": datetime.now().isoformat(),
            "status": "ready"
        }
        save_session_state(self.session_state)
        # 更新配置中的 pid
        self.config["last_session_pid"] = self.session_state["pid"]
        save_config(self.config)
        return session

    def get_session(self):
        """获取或创建 Stata 会话（单例模式）"""
        if self._session is None or not self._session.is_alive():
            self._session = self._create_session()
        return self._session

    def execute(self, code, timeout=None):
        """执行 Stata 代码"""
        if timeout is None:
            timeout = self.config.get("command_timeout", 120)

        session = self.get_session()
        result = session.execute(code, timeout=timeout)

        # 更新活动时间
        self.session_state["last_activity"] = datetime.now().isoformat()
        save_session_state(self.session_state)

        # 记录日志
        self._log_execution(code, result)

        return result

    def execute_file(self, file_path, timeout=None):
        """执行 .do 文件"""
        if timeout is None:
            timeout = self.config.get("file_timeout", 300)

        session = self.get_session()
        result = session.execute_file(file_path, timeout=timeout)

        self.session_state["last_activity"] = datetime.now().isoformat()
        save_session_state(self.session_state)

        self._log_execution(f"do {file_path}", result)

        return result

    def execute_template(self, template_name, params, timeout=None, templates_dir=None):
        """加载模板，替换占位符，执行"""
        if templates_dir is None:
            skill_dir = os.path.dirname(os.path.abspath(__file__))
            templates_dir = os.path.join(os.path.dirname(skill_dir), "templates")

        template_path = os.path.join(templates_dir, f"{template_name}.do")

        if not os.path.exists(template_path):
            raise FileNotFoundError(f"模板文件不存在: {template_path}")

        # 加载模板
        with open(template_path, "r", encoding="utf-8") as f:
            template_content = f.read()

        # 替换占位符
        code = self._replace_placeholders(template_content, params)

        # 执行
        return self.execute(code, timeout=timeout)

    def _replace_placeholders(self, template, params):
        """替换模板占位符

        占位符格式：${VAR_NAME} 或 $VAR_NAME
        """
        result = template

        # 替换 ${VAR} 格式
        for key, value in params.items():
            if value is not None:
                pattern = r'\$\{' + key + r'\}'
                result = re.sub(pattern, str(value), result)

        # 替换 $VAR 格式（Stata global macro）
        for key, value in params.items():
            if value is not None:
                # 只替换独立的 $VAR，不替换 ${VAR}
                pattern = r'\$' + key + r'(?![\w\{])'
                result = re.sub(pattern, str(value), result)

        return result

    def get_session_status(self):
        """返回会话状态"""
        session = self._session
        status = {
            "has_session": session is not None,
            "is_alive": session is not None and session.is_alive(),
            "pid": self.session_state.get("pid"),
            "session_id": self.session_state.get("session_id"),
            "last_activity": self.session_state.get("last_activity"),
        }

        if session and session.is_alive():
            # 尝试获取 Stata 内部状态
            try:
                result = session.execute("display \"Dataset: \" `c(filename)' \" | Obs: \" _N \" | Vars: \" _Nvar", timeout=5)
                if result["success"]:
                    status["stata_state"] = result["output"].strip()
            except:
                pass

        return status

    def reset(self):
        """重置会话"""
        if self._session is not None:
            self._session.stop()
            self._session = None

        self.session_state = {
            "session_id": None,
            "pid": None,
            "last_activity": None,
            "status": "reset"
        }
        save_session_state(self.session_state)

    def _log_execution(self, code, result):
        """记录执行日志"""
        log_file = os.path.join(self.log_dir, f"execution_{datetime.now().strftime('%Y%m%d')}.log")

        log_entry = f"""
========================================
[{datetime.now().isoformat()}]
代码:
{code[:500]}{'...' if len(code) > 500 else ''}
结果:
- 成功: {result['success']}
- 耗时: {result['elapsed_seconds']}s
- 错误: {result.get('error', '')}
输出摘要:
{result['output'][:300]}{'...' if len(result['output']) > 300 else ''}
========================================
"""

        with open(log_file, "a", encoding="utf-8") as f:
            f.write(log_entry)

# ============================================================
# 辅助函数
# ============================================================

def parse_regression_output(output):
    """解析 Stata 回归输出，提取系数表"""
    lines = output.split('\n')
    coefficients = []

    # 寻找系数表
    in_coef_table = False
    for line in lines:
        if 'Coefficient' in line or 'coef' in line.lower():
            in_coef_table = True
            continue

        if in_coef_table:
            # 解析系数行
            parts = line.strip().split()
            if len(parts) >= 4 and parts[0] not in ['', '---', 'Source', 'Total', 'Model', 'Residual']:
                try:
                    coef = {
                        "variable": parts[0],
                        "coefficient": parts[1] if len(parts) > 1 else None,
                        "std_err": parts[2] if len(parts) > 2 else None,
                        "t_stat": parts[3] if len(parts) > 3 else None,
                        "p_value": parts[4] if len(parts) > 4 else None,
                    }
                    coefficients.append(coef)
                except:
                    pass

            # 遇到空行或分隔线结束
            if line.strip() == '' or '---' in line:
                in_coef_table = False

    return {
        "coefficients": coefficients,
        "n_obs": None,  # 需要从 "Number of obs" 行提取
        "r_squared": None,
    }

# ============================================================
# CLI 入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Stata Runner - Stata 执行封装")
    parser.add_argument("--test", action="store_true", help="测试 Stata 连接")
    parser.add_argument("--execute", type=str, help="执行 Stata 代码")
    parser.add_argument("--file", type=str, help="执行 .do 文件")
    parser.add_argument("--template", type=str, help="模板名称")
    parser.add_argument("--params", type=str, help="模板参数 (JSON)")
    parser.add_argument("--status", action="store_true", help="查看会话状态")
    parser.add_argument("--reset", action="store_true", help="重置会话")
    parser.add_argument("--config", type=str, help="配置文件路径")

    args = parser.parse_args()

    runner = StataRunner(config_path=args.config)

    if args.test:
        print("测试 Stata 连接...")
        result = runner.execute("sysuse auto, clear\nsummarize\nregress price mpg weight")
        print(f"成功: {result['success']}")
        print(f"耗时: {result['elapsed_seconds']}s")
        if result['output']:
            print("输出:")
            print(result['output'][-1000:])

    elif args.execute:
        result = runner.execute(args.execute)
        print(f"成功: {result['success']}")
        print(result['output'])

    elif args.file:
        result = runner.execute_file(args.file)
        print(f"成功: {result['success']}")
        print(result['output'])

    elif args.template:
        params = json.loads(args.params) if args.params else {}
        result = runner.execute_template(args.template, params)
        print(f"成功: {result['success']}")
        print(result['output'])

    elif args.status:
        status = runner.get_session_status()
        print(json.dumps(status, indent=2))

    elif args.reset:
        runner.reset()
        print("会话已重置")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()