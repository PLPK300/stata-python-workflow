#!/usr/bin/env python3
"""
快速入门示例 - Stata Python Workflow
===================================
演示如何使用 StataRunner 和 WorkflowExecutor

运行：
    python examples/quickstart.py
"""
import os
import sys

# 添加 scripts 目录到路径
script_dir = os.path.join(os.path.dirname(__file__), '..', 'scripts')
sys.path.insert(0, script_dir)

from stata_runner import StataRunner
from workflow_executor import WorkflowExecutor

def test_basic_connection():
    """测试 1: 基础 Stata 连接"""
    print("=" * 50)
    print("测试 1: 基础 Stata 连接")
    print("=" * 50)

    runner = StataRunner()

    # 测试执行简单代码
    result = runner.execute("sysuse auto, clear\nsummarize price mpg weight")

    print(f"成功: {result['success']}")
    print(f"耗时: {result['elapsed_seconds']}s")
    print(f"输出摘要:")
    print(result['output'][:500] if result['output'] else "无输出")

    return result['success']


def test_regression():
    """测试 2: 执行回归分析"""
    print("\n" + "=" * 50)
    print("测试 2: 执行回归分析")
    print("=" * 50)

    runner = StataRunner()

    # 执行回归
    code = """
sysuse auto, clear
regress price mpg weight
estimates store model1
regress price mpg weight foreign
estimates store model2
esttab model1 model2, b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01)
"""

    result = runner.execute(code)

    print(f"成功: {result['success']}")
    print(f"输出:")
    print(result['output'][-1000:] if result['output'] else "无输出")

    return result['success']


def test_template():
    """测试 3: 执行模板"""
    print("\n" + "=" * 50)
    print("测试 3: 执行模板")
    print("=" * 50)

    runner = StataRunner()

    # 使用 auto 数据模拟面板分析
    params = {
        "ROOT": "D:/claudecodeworspace2/stata-python-workflow",
        "DATA": "auto.dta",
        "y": "price",
        "x": "mpg",
        "controls": "weight",
        "panel_id": "make",
        "time_id": "rep78",
        "cluster": "make",
        "output_dir": "./output/",
        "log_dir": "./logs/"
    }

    try:
        result = runner.execute_template("00_data_audit", params)
        print(f"模板执行成功: {result['success']}")
        print(f"输出摘要:")
        print(result['output'][:500] if result['output'] else "无输出")
        return result['success']
    except FileNotFoundError as e:
        print(f"模板文件未找到: {e}")
        return False


def test_workflow():
    """测试 4: 执行完整 workflow"""
    print("\n" + "=" * 50)
    print("测试 4: 执行完整 workflow (模拟)")
    print("=" * 50)

    executor = WorkflowExecutor()

    # 模拟参数
    params = {
        "ROOT": "D:/claudecodeworspace2/stata-python-workflow",
        "DATA": "auto.dta",
        "y": "price",
        "x": "mpg",
        "controls": "weight",
        "panel_id": "make",
        "time_id": "rep78",
        "cluster": "make",
        "output_dir": "./output/",
        "log_dir": "./logs/"
    }

    # 列出可用模块
    print("可用研究设计类型:")
    for design, modules in executor.select_modules.__self__.DESIGN_MODULES.items():
        print(f"  {design}: {modules}")

    # 尝试执行单个模块
    print("\n尝试执行单个模块 (00_data_audit):")
    try:
        result, executed_code = executor.run_module("00_data_audit", params)
        print(f"模块执行成功: {result['success']}")
        print(f"执行的代码长度: {len(executed_code)} 字符")
        return result['success']
    except Exception as e:
        print(f"执行失败: {e}")
        return False


def test_export():
    """测试 5: 导出传统 do 文件"""
    print("\n" + "=" * 50)
    print("测试 5: 导出传统 do 文件")
    print("=" * 50)

    executor = WorkflowExecutor()

    # 模拟已有执行结果
    executor.params = {
        "ROOT": "D:/claudecodeworspace2/stata-python-workflow",
        "DATA": "auto.dta",
        "y": "price",
        "x": "mpg",
        "controls": "weight",
        "panel_id": "make",
        "time_id": "rep78",
        "cluster": "make",
        "output_dir": "./output/",
    }

    executor.progress = {
        "design": "panel",
        "completed_steps": ["00_data_audit", "02_baseline"],
        "executed_code": {
            "00_data_audit": "* 数据审计代码\nsysuse auto, clear\nsummarize",
            "02_baseline": "* 基准回归代码\nregress price mpg weight"
        }
    }

    try:
        output_file = executor.export_final_do(output_file="./output/test_final.do")
        print(f"导出成功: {output_file}")

        # 读取并显示内容
        with open(output_file, "r", encoding="utf-8") as f:
            content = f.read()
        print(f"\n导出内容预览:")
        print(content[:500])
        return True
    except Exception as e:
        print(f"导出失败: {e}")
        return False


def main():
    """运行所有测试"""
    print("Stata Python Workflow - 快速入门示例")
    print("=" * 50)
    print()

    results = []

    # 运行测试
    results.append(("基础连接", test_basic_connection()))
    results.append(("回归分析", test_regression()))
    results.append(("模板执行", test_template()))
    results.append(("Workflow", test_workflow()))
    results.append(("导出 do 文件", test_export()))

    # 总结
    print("\n" + "=" * 50)
    print("测试总结")
    print("=" * 50)

    for name, success in results:
        status = "✓ 成功" if success else "✗ 失败"
        print(f"  {name}: {status}")

    total_success = sum(1 for _, s in results if s)
    print(f"\n总计: {total_success}/{len(results)} 测试成功")


if __name__ == "__main__":
    main()