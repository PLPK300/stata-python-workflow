#!/usr/bin/env python3
"""
Workflow Executor - 多步骤流程编排器
==================================
按研究设计类型选择模块组合，执行完整 workflow

用法：
    python workflow_executor.py --design panel --config ./stata_workflow_config.json
    python workflow_executor.py --run-module 02_baseline --params '{"y":"price","x":"mpg"}'
"""
import os
import sys
import json
import argparse
import time
from datetime import datetime
from pathlib import Path

# 导入同目录下的模块
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SCRIPT_DIR)

from stata_runner import StataRunner

# ============================================================
# 模块选择规则（复用 rule_index.md）
# ============================================================

DESIGN_MODULES = {
    # 规则一：普通面板相关研究
    "panel": ["00_data_audit", "01_variable_prep", "02_baseline", "03_robustness", "04_mechanism", "05_heterogeneity"],

    # 规则二：政策冲击 / 准自然实验
    "did": ["00_data_audit", "01_variable_prep", "06_did", "08_parallel_trend", "11_event_study", "12_placebo", "03_robustness", "04_mechanism", "05_heterogeneity"],

    # 规则三：强内生性风险
    "iv": ["00_data_audit", "01_variable_prep", "02_baseline", "09_iv_2sls", "03_robustness", "04_mechanism", "05_heterogeneity"],

    # 规则四：样本选择偏误
    "heckman": ["00_data_audit", "01_variable_prep", "02_baseline", "10_heckman", "03_robustness"],

    # 规则五：处理组与对照组不平衡
    "psm": ["00_data_audit", "01_variable_prep", "07_psm", "02_baseline", "03_robustness"],

    # PSM-DID 组合
    "psm-did": ["00_data_audit", "01_variable_prep", "07_psm", "06_did", "08_parallel_trend", "12_placebo"],
}

# ============================================================
# Workflow Executor 类
# ============================================================

class WorkflowExecutor:
    """多步骤流程编排器"""

    def __init__(self, project_dir=None, config_path=None):
        self.project_dir = project_dir or os.getcwd()
        self.runner = StataRunner(config_path=config_path)
        self.progress = {
            "design": None,
            "current_step": None,
            "completed_steps": [],
            "failed_steps": [],
            "results": {},
            "executed_code": {},  # 存储实际执行的代码（已替换占位符）
            "start_time": None,
            "end_time": None,
        }
        self.params = {}  # 存储当前使用的参数
        self.log_dir = self.runner.log_dir
        self.output_dir = self.runner.config.get("default_output_dir", "./output/")

        # 确保目录存在
        os.makedirs(self.log_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def select_modules(self, design_type):
        """根据研究设计类型选择模块组合"""
        if design_type not in DESIGN_MODULES:
            raise ValueError(f"未知研究设计类型: {design_type}. 可选: {list(DESIGN_MODULES.keys())}")
        return DESIGN_MODULES[design_type]

    def run_workflow(self, design_type, params, stop_on_error=True):
        """执行完整 workflow"""
        modules = self.select_modules(design_type)
        self.params = params  # 保存参数供后续导出使用

        self.progress["design"] = design_type
        self.progress["start_time"] = datetime.now().isoformat()

        results = {}

        for i, module_name in enumerate(modules):
            self.progress["current_step"] = module_name

            print(f"\n[{i+1}/{len(modules)}] 执行模块: {module_name}")

            try:
                result, executed_code = self.run_module(module_name, params)
                results[module_name] = result
                self.progress["executed_code"][module_name] = executed_code

                if result["success"]:
                    self.progress["completed_steps"].append(module_name)
                    print(f"  ✓ 完成 ({result['elapsed_seconds']}s)")
                else:
                    self.progress["failed_steps"].append(module_name)
                    print(f"  ✗ 失败: {result.get('error', '未知错误')[:100]}")

                    if stop_on_error:
                        print(f"\n停止执行（模块 {module_name} 失败）")
                        break

            except Exception as e:
                self.progress["failed_steps"].append(module_name)
                results[module_name] = {"success": False, "error": str(e)}
                print(f"  ✗ 异常: {str(e)[:100]}")

                if stop_on_error:
                    break

        self.progress["current_step"] = None
        self.progress["end_time"] = datetime.now().isoformat()
        self.progress["results"] = results

        # 保存进度
        self._save_progress()

        return {
            "success": len(self.progress["failed_steps"]) == 0,
            "completed": self.progress["completed_steps"],
            "failed": self.progress["failed_steps"],
            "results": results,
        }

    def run_module(self, module_name, params):
        """执行单个模块，返回 (result, executed_code)"""
        # 获取模板路径
        skill_dir = os.path.dirname(SCRIPT_DIR)
        templates_dir = os.path.join(skill_dir, "templates")

        template_path = os.path.join(templates_dir, f"{module_name}.do")

        if not os.path.exists(template_path):
            # 如果模板不存在，尝试生成默认模板
            print(f"  模板不存在，生成默认模板...")
            self._generate_default_template(module_name, templates_dir)

        # 读取模板内容
        with open(template_path, "r", encoding="utf-8") as f:
            template_content = f.read()

        # 替换占位符
        executed_code = self._replace_placeholders(template_content, params)

        # 执行
        result = self.runner.execute(executed_code, timeout=300)

        # 记录到 specification registry
        self._log_specification(module_name, params, result)

        return result, executed_code

    def _replace_placeholders(self, template, params):
        """替换模板占位符"""
        import re
        result = template

        # 替换 ${VAR} 格式
        for key, value in params.items():
            if value is not None:
                pattern = r'\$\{' + key + r'\}'
                result = re.sub(pattern, str(value), result)

        # 替换 $VAR 格式（Stata global macro）
        for key, value in params.items():
            if value is not None:
                pattern = r'\$' + key + r'(?![\w\{])'
                result = re.sub(pattern, str(value), result)

        return result

    def _generate_default_template(self, module_name, templates_dir):
        """生成默认模板（简化版）"""
        default_template = f'''
* ============================================================
* {module_name}.do - 自动生成模板
* ============================================================

set more off, permanently

di "执行模块: {module_name}"
di "参数: " "${y} ${x} ${controls}"

* 请根据实际需求补充代码

'''
        os.makedirs(templates_dir, exist_ok=True)
        with open(os.path.join(templates_dir, f"{module_name}.do"), "w", encoding="utf-8") as f:
            f.write(default_template)

    def get_progress(self):
        """返回执行进度"""
        return self.progress

    def rollback(self, module_name):
        """回退到指定模块（清除后续结果）"""
        # 找到模块位置
        modules = DESIGN_MODULES.get(self.progress["design"], [])

        if module_name not in modules:
            raise ValueError(f"模块 {module_name} 不在当前 workflow 中")

        idx = modules.index(module_name)

        # 清除后续模块的 completed 记录
        subsequent = modules[idx+1:]
        self.progress["completed_steps"] = [m for m in self.progress["completed_steps"] if m not in subsequent]
        self.progress["failed_steps"] = [m for m in self.progress["failed_steps"] if m not in subsequent]

        print(f"回退到 {module_name}，清除后续模块: {subsequent}")

        self._save_progress()

    # ============================================================
    # 传统 do 文件导出（核心功能）
    # ============================================================

    def export_final_do(self, output_file=None, include_header=True):
        """
        导出传统风格 do 文件

        特点：
        - 线性执行，无宏、无循环
        - 路径和变量名写死（已替换占位符）
        - 清晰注释，便于审稿对接
        - 可直接在 Stata 中独立运行

        参数：
            output_file: 输出文件路径，默认为 output/final_analysis_YYYYMMDD.do
            include_header: 是否包含文件头

        返回：
            导出的文件路径
        """
        if not self.progress["completed_steps"]:
            raise ValueError("没有已完成的模块，无法导出")

        if output_file is None:
            date_str = datetime.now().strftime("%Y%m%d")
            output_file = os.path.join(self.output_dir, f"final_analysis_{date_str}.do")

        # 生成文件内容
        content = self._generate_traditional_do(include_header)

        # 写入文件
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"传统 do 文件已导出: {output_file}")

        # 同时生成参数说明文件
        params_file = os.path.join(self.output_dir, "analysis_parameters.txt")
        self._export_params_summary(params_file)

        return output_file

    def _generate_traditional_do(self, include_header=True):
        """生成传统风格 do 文件内容"""
        lines = []

        # 文件头
        if include_header:
            lines.append("* ============================================================")
            lines.append(f"* 实证分析最终代码 - 传统风格")
            lines.append(f"* 生成日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            lines.append(f"* 研究设计: {self.progress['design']}")
            lines.append("* ============================================================")
            lines.append("")
            lines.append("* 说明：")
            lines.append("* 本文件由 Python workflow 工具自动生成")
            lines.append("* 所有占位符已替换为实际值，可直接在 Stata 中运行")
            lines.append("* 无宏、无循环，线性执行，便于审稿对接")
            lines.append("* ============================================================")
            lines.append("")
            lines.append("set more off, permanently")
            lines.append("clear all")
            lines.append("")

        # 参数说明
        if self.params:
            lines.append("* --- 参数设定 ---")
            lines.append(f"* 因变量(Y): {self.params.get('y', '')}")
            lines.append(f"* 自变量(X): {self.params.get('x', '')}")
            lines.append(f"* 控制变量: {self.params.get('controls', '')}")
            lines.append(f"* 面板ID: {self.params.get('panel_id', 'code')}")
            lines.append(f"* 时间ID: {self.params.get('time_id', 'year')}")
            lines.append(f"* 聚类层级: {self.params.get('cluster', 'code')}")
            lines.append(f"* 数据路径: {self.params.get('ROOT', '')}/{self.params.get('DATA', '')}")
            lines.append("")

        # 按顺序输出各模块代码
        modules = DESIGN_MODULES.get(self.progress["design"], [])

        for module_name in modules:
            if module_name not in self.progress["executed_code"]:
                continue

            executed_code = self.progress["executed_code"][module_name]

            # 模块分隔
            lines.append("")
            lines.append("* ============================================================")
            lines.append(f"* 模块: {module_name}")
            lines.append("* ============================================================")
            lines.append("")

            # 处理代码：移除模板风格的注释，保留核心命令
            processed_code = self._process_code_for_export(executed_code)
            lines.append(processed_code)

        # 文件尾
        lines.append("")
        lines.append("* ============================================================")
        lines.append("* 分析完成")
        lines.append(f"* 完成模块: {', '.join(self.progress['completed_steps'])}")
        lines.append("* ============================================================")

        return "\n".join(lines)

    def _process_code_for_export(self, code):
        """
        处理代码，转换为传统风格

        主要处理：
        - 移除冗余注释
        - 清理多余的空行
        - 保留核心 Stata 命令
        - 确保路径格式正确（Windows 正斜杠）
        """
        import re

        lines = code.split('\n')
        output_lines = []

        skip_patterns = [
            r'^\$\{',  # 未替换的占位符行
            r'^\* 生成时间:',  # 自动生成时间
            r'^\* 结果分类:',  # 结果分类标记
            r'^\* 占位符:',  # 占位符说明
        ]

        for line in lines:
            # 跳过空行（但保留少量空行用于分隔）
            stripped = line.strip()

            if not stripped:
                # 保留空行用于分隔段落
                if output_lines and output_lines[-1].strip():
                    output_lines.append("")
                continue

            # 检查是否需要跳过
            skip = False
            for pattern in skip_patterns:
                if re.match(pattern, stripped):
                    skip = True
                    break

            if skip:
                continue

            # 修复路径格式（确保使用正斜杠）
            if '"' in line and ('/' in line or '\\' in line):
                # 将反斜杠替换为正斜杠
                line = line.replace('\\', '/')

            output_lines.append(line)

        # 清理多余空行
        final_lines = []
        prev_empty = False
        for line in output_lines:
            is_empty = not line.strip()
            if is_empty and prev_empty:
                continue
            final_lines.append(line)
            prev_empty = is_empty

        return "\n".join(final_lines)

    def _export_params_summary(self, params_file):
        """导出参数说明文件"""
        content = f"""
============================================================
实证分析参数说明
生成日期: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
============================================================

研究设计类型: {self.progress['design']}

核心参数:
  - 因变量(Y): {self.params.get('y', '')}
  - 自变量(X): {self.params.get('x', '')}
  - 控制变量: {self.params.get('controls', '')}

面板参数:
  - 面板ID变量: {self.params.get('panel_id', 'code')}
  - 时间ID变量: {self.params.get('time_id', 'year')}
  - 聚类层级: {self.params.get('cluster', 'code')}
  - 行业固定效应: {self.params.get('fe_vars', 'Sicda')}

路径参数:
  - 项目根目录: {self.params.get('ROOT', '')}
  - 数据文件: {self.params.get('DATA', '')}
  - 输出目录: {self.params.get('output_dir', './output/')}

执行模块（按顺序）:
{chr(10).join(['  ' + str(i+1) + '. ' + m for i, m in enumerate(self.progress['completed_steps'])])}

============================================================
"""
        with open(params_file, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"参数说明已导出: {params_file}")

    def _save_progress(self):
        """保存进度到 JSON 文件"""
        progress_file = os.path.join(self.output_dir, "workflow_progress.json")
        with open(progress_file, "w", encoding="utf-8") as f:
            json.dump(self.progress, f, indent=2, ensure_ascii=False)

    def _log_specification(self, module_name, params, result):
        """记录到 specification registry"""
        registry_file = os.path.join(self.log_dir, "specification_registry.csv")

        # 确定结果分类
        if module_name in ["02_baseline"]:
            result_type = "baseline"
        elif module_name.startswith("03") or module_name in ["12_placebo"]:
            result_type = "robustness"
        else:
            result_type = "exploratory"

        entry = {
            "timestamp": datetime.now().isoformat(),
            "module": module_name,
            "design": self.progress.get("design", ""),
            "y": params.get("y", ""),
            "x": params.get("x", ""),
            "controls": str(params.get("controls", "")),
            "panel_id": params.get("panel_id", ""),
            "time_id": params.get("time_id", ""),
            "cluster": params.get("cluster", ""),
            "result_type": result_type,
            "success": result["success"],
            "elapsed_seconds": result.get("elapsed_seconds", ""),
        }

        # 写入 CSV（追加模式）
        import csv
        file_exists = os.path.exists(registry_file)

        with open(registry_file, "a", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=entry.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(entry)

# ============================================================
# CLI 入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Workflow Executor - 多步骤流程编排")
    parser.add_argument("--design", type=str, help="研究设计类型 (panel/did/iv/heckman/psm/psm-did)")
    parser.add_argument("--config", type=str, help="项目配置文件路径")
    parser.add_argument("--params", type=str, help="参数 (JSON)")
    parser.add_argument("--run-module", type=str, help="执行单个模块")
    parser.add_argument("--progress", action="store_true", help="查看进度")
    parser.add_argument("--rollback", type=str, help="回退到指定模块")
    parser.add_argument("--list-modules", action="store_true", help="列出所有可用模块")
    parser.add_argument("--export-do", type=str, nargs='?', const=None, help="导出传统风格 do 文件（可选指定输出路径）")

    args = parser.parse_args()

    executor = WorkflowExecutor(config_path=args.config)

    if args.list_modules:
        print("可用研究设计类型及模块:")
        for design, modules in DESIGN_MODULES.items():
            print(f"\n  {design}:")
            for m in modules:
                print(f"    - {m}")

    elif args.design:
        params = json.loads(args.params) if args.params else {}
        result = executor.run_workflow(args.design, params)
        print(f"\nWorkflow 完成!")
        print(f"  成功模块: {result['completed']}")
        print(f"  失败模块: {result['failed']}")

        # 如果全部成功，提示可以导出
        if result['success']:
            print(f"\n提示: 可以使用 --export-do 导出传统风格 do 文件")

    elif args.run_module:
        params = json.loads(args.params) if args.params else {}
        result, executed_code = executor.run_module(args.run_module, params)
        print(f"模块 {args.run_module} 执行结果:")
        print(f"  成功: {result['success']}")
        print(f"  耗时: {result['elapsed_seconds']}s")

    elif args.progress:
        progress = executor.get_progress()
        print(json.dumps(progress, indent=2))

    elif args.rollback:
        executor.rollback(args.rollback)
        print(f"已回退到 {args.rollback}")

    elif args.export_do:
        # 导出传统 do 文件
        output_path = args.export_do  # None 表示使用默认路径
        try:
            exported_file = executor.export_final_do(output_file=output_path)
            print(f"\n导出成功!")
            print(f"  do 文件: {exported_file}")
            print(f"  参数说明: {executor.output_dir}/analysis_parameters.txt")
        except ValueError as e:
            print(f"导出失败: {e}")
            print("提示: 需要先执行 workflow 才能导出")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()