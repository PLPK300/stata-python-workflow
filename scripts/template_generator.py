#!/usr/bin/env python3
"""
Template Generator - do 文件模板生成器
===================================
定义并渲染 Stata do 文件模板

用法：
    python template_generator.py --list
    python template_generator.py --generate 02_baseline --params '{"y":"price","x":"mpg"}' --output ./output/
"""
import os
import sys
import json
import argparse
from pathlib import Path

# ============================================================
# 模板定义
# ============================================================

TEMPLATES = {
    "00_data_audit": '''
* ============================================================
* 00_数据审计.do - 数据集结构审计
* 生成时间: {generated_time}
* ============================================================

set more off, permanently

* --- 全局路径 ---
global ROOT "{ROOT}"
global DATA "${ROOT}/{DATA}"
${GLOBAL_PATHS}

* --- 日志 ---
cap log close
log using "{log_dir}/data_audit.log", replace text

* ============================================================
* 数据集基本信息
* ============================================================
di "============================================"
di "数据集审计"
di "============================================"

use "${DATA}", clear

di ">>> 样本量:"
count

di ">>> 变量列表:"
describe

di ">>> 变量摘要:"
summarize

di ">>> 缺失值统计:"
misstable summarize

* ============================================================
* 面板结构检查
* ============================================================
di ""
di "============================================"
di "面板结构检查"
di "============================================"

* 检查面板 ID
capture confirm variable {panel_id}
if _rc == 0 {
    di "面板ID变量: {panel_id}"
    tab {panel_id}, missing
}

* 检查时间 ID
capture confirm variable {time_id}
if _rc == 0 {
    di "时间ID变量: {time_id}"
    tab {time_id}, missing
}

* 检查重复观测
capture duplicates report {panel_id} {time_id}
if _rc == 0 {
    di "面板重复检查:"
    duplicates report {panel_id} {time_id}
}

* ============================================================
* 关键变量检查
* ============================================================
di ""
di "============================================"
di "关键变量检查"
di "============================================"

${KEY_VARIABLES_CHECK}

log close

di "数据审计完成！"
''',

    "01_variable_prep": '''
* ============================================================
* 01_变量整理.do - 变量清洗与构造
* 生成时间: {generated_time}
* ============================================================

set more off, permanently

global ROOT "{ROOT}"
global DATA "${ROOT}/{DATA}"
global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/variable_prep.log", replace text

* ============================================================
* 加载数据
* ============================================================
use "${DATA}", clear

di "原始数据: " _N " 观测值"

* ============================================================
* 样本筛选
* ============================================================
${SAMPLE_FILTER}

di "筛选后: " _N " 观测值"

* ============================================================
* 缩尾处理
* ============================================================
${WINSORIZE}

* ============================================================
* 变量构造
* ============================================================
${VARIABLE_CONSTRUCTION}

* ============================================================
* 变量标签
* ============================================================
${VARIABLE_LABELS}

* ============================================================
* 面板设置
* ============================================================
xtset {panel_id} {time_id}

* ============================================================
* 保存处理后的数据
* ============================================================
save "${OUTPUT}/analysis_prepared.dta", replace

di "处理后数据已保存: ${OUTPUT}/analysis_prepared.dta"

log close
''',

    "02_baseline": '''
* ============================================================
* 02_基准回归.do - Baseline 回归分析
* 生成时间: {generated_time}
* 结果分类: baseline
* ============================================================

set more off, permanently

global ROOT "{ROOT}"
global DATA "${ROOT}/{DATA}"
global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/baseline_regression.log", replace text

* ============================================================
* 加载处理后的数据
* ============================================================
use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "基准回归分析"
di "============================================"

* ============================================================
* 模型 1: 基础回归（仅核心变量）
* ============================================================
di ""
di ">>> 模型1: 仅核心变量"

${REGRESSION_METHOD} {y} {x}, ${BASE_FE_OPTIONS}

estimates store m1

* ============================================================
* 模型 2: 加入控制变量
* ============================================================
di ""
di ">>> 模型2: 加入控制变量"

${REGRESSION_METHOD} {y} {x} ${controls}, ${FULL_FE_OPTIONS}

estimates store m2

* ============================================================
* 模型 3-4: 替代因变量（如有）
* ============================================================
${ALTERNATIVE_Y}

* ============================================================
* 模型 5-6: 固定效应模型
* ============================================================
${FE_MODELS}

* ============================================================
* 导出结果
* ============================================================
esttab ${ESTTAB_MODELS} using "${OUTPUT}/baseline_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${ESTTAB_OPTIONS}

di "基准回归结果已导出: ${OUTPUT}/baseline_results.rtf"

* 同时导出 JSON 格式（供后续处理）
${JSON_EXPORT}

log close
''',

    "03_robustness": '''
* ============================================================
* 03_稳健性检验.do - Robustness 检验
* 生成时间: {generated_time}
* 结果分类: robustness
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/robustness.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "稳健性检验"
di "============================================"

* ============================================================
* R1: 替代自变量
* ============================================================
${ALTERNATIVE_X}

* ============================================================
* R2: 替代因变量
* ============================================================
${ALTERNATIVE_Y_ROBUST}

* ============================================================
* R3: 双向固定效应
* ============================================================
${TWO_WAY_FE}

* ============================================================
* R4: 替代聚类方式
* ============================================================
${ALTERNATIVE_CLUSTER}

* ============================================================
* R5: 加入更多固定效应
* ============================================================
${MORE_FE}

* ============================================================
* 导出结果
* ============================================================
esttab ${ROBUSTNESS_MODELS} using "${OUTPUT}/robustness_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${ROBUSTNESS_OPTIONS}

log close
''',

    "04_mechanism": '''
* ============================================================
* 04_机制检验.do - Mechanism 分析
* 生成时间: {generated_time}
* 结果分类: mechanism
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/mechanism.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "机制检验"
di "============================================"

* ============================================================
* 机制变量检验
* ============================================================
${MECHANISM_TESTS}

* ============================================================
* 导出结果
* ============================================================
esttab ${MECHANISM_MODELS} using "${OUTPUT}/mechanism_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${MECHANISM_OPTIONS}

log close
''',

    "05_heterogeneity": '''
* ============================================================
* 05_异质性分析.do - Heterogeneity 分析
* 生成时间: {generated_time}
* 结果分类: heterogeneity
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/heterogeneity.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "异质性分析"
di "============================================"

* ============================================================
* 分组回归
* ============================================================
${GROUP_REGRESSION}

* ============================================================
* 交互项检验
* ============================================================
${INTERACTION_TEST}

* ============================================================
* 导出结果
* ============================================================
esttab ${HETERO_MODELS} using "${OUTPUT}/heterogeneity_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${HETERO_OPTIONS}

log close
''',

    "06_did": '''
* ============================================================
* 06_DID.do - 双重差分分析
* 生成时间: {generated_time}
* 结果分类: did
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/did.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "双重差分分析"
di "============================================"

* ============================================================
* DID 变量构造
* ============================================================
${DID_VARIABLES}

* ============================================================
* 基础 DID 回归
* ============================================================
${DID_BASE_REGRESSION}

* ============================================================
* 加入固定效应
* ============================================================
${DID_FE_REGRESSION}

* ============================================================
* 导出结果
* ============================================================
esttab ${DID_MODELS} using "${OUTPUT}/did_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${DID_OPTIONS}

log close
''',

    "07_psm": '''
* ============================================================
* 07_PSM.do - 倾向得分匹配
* 生成时间: {generated_time}
* 结果分类: psm
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/psm.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "倾向得分匹配"
di "============================================"

* ============================================================
* PSM 匹配
* ============================================================
${PSM_MATCHING}

* ============================================================
* 匹配后回归
* ============================================================
${PSM_REGRESSION}

log close
''',

    "08_parallel_trend": '''
* ============================================================
* 08_平行趋势检验.do - 平行趋势检验
* 生成时间: {generated_time}
* 结果分类: parallel_trend
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/parallel_trend.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "平行趋势检验"
di "============================================"

* ============================================================
* 事件研究图
* ============================================================
${EVENT_STUDY}

log close
''',

    "09_iv_2sls": '''
* ============================================================
* 09_IV_2SLS.do - 工具变量回归
* 生成时间: {generated_time}
* 结果分类: iv
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/iv_2sls.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "工具变量回归"
di "============================================"

* ============================================================
* 一阶段回归
* ============================================================
${FIRST_STAGE}

* ============================================================
* 二阶段回归
* ============================================================
${SECOND_STAGE}

* ============================================================
* 导出结果
* ============================================================
esttab ${IV_MODELS} using "${OUTPUT}/iv_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${IV_OPTIONS}

log close
''',

    "10_heckman": '''
* ============================================================
* 10_Heckman.do - Heckman 选择模型
* 生成时间: {generated_time}
* 结果分类: heckman
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/heckman.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "Heckman 选择模型"
di "============================================"

* ============================================================
* 选择方程
* ============================================================
${SELECTION_EQUATION}

* ============================================================
* Heckman 两步法
* ============================================================
${HECKMAN_TWOSTEP}

log close
''',

    "11_event_study": '''
* ============================================================
* 11_事件研究.do - Event Study
* 生成时间: {generated_time}
* 结果分类: event_study
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/event_study.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "事件研究"
di "============================================"

* ============================================================
* 动态效应
* ============================================================
${DYNAMIC_EFFECTS}

log close
''',

    "12_placebo": '''
* ============================================================
* 12_Placebo检验.do - Placebo 检验
* 生成时间: {generated_time}
* 结果分类: placebo
* ============================================================

set more off, permanently

global OUTPUT "{output_dir}"
${GLOBAL_PATHS}

cap log close
log using "{log_dir}/placebo.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "Placebo 检验"
di "============================================"

* ============================================================
* 随机处理组
* ============================================================
${RANDOM_TREATMENT}

* ============================================================
* 伪政策时点
* ============================================================
${FAKE_POLICY_TIME}

* ============================================================
* 导出结果
* ============================================================
esttab ${PLACEBO_MODELS} using "${OUTPUT}/placebo_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${PLACEBO_OPTIONS}

log close
''',

    "99_master": '''
* ============================================================
* 99_master.do - 主控脚本
* 生成时间: {generated_time}
* ============================================================

set more off, permanently

* --- 全局路径 ---
global ROOT "{ROOT}"
global DATA "${ROOT}/{DATA}"
global OUTPUT "{output_dir}"
global LOGS "{log_dir}"
global TEMP "{temp_dir}"

cap mkdir "${OUTPUT}"
cap mkdir "${LOGS}"
cap mkdir "${TEMP}"

* --- 全局变量 ---
global Y "{y}"
global X "{x}"
global CONTROLS "{controls}"
global PANEL_ID "{panel_id}"
global TIME_ID "{time_id}"
global CLUSTER "{cluster}"

* --- 执行顺序 ---
${EXECUTION_SEQUENCE}

di ""
di "============================================"
di "全部完成！"
di "============================================"
'''
}

# ============================================================
# 参数占位符映射
# ============================================================

PLACEHOLDER_DEFAULTS = {
    "ROOT": "./",
    "DATA": "main.dta",
    "y": "y",
    "x": "x",
    "controls": "",
    "panel_id": "code",
    "time_id": "year",
    "cluster": "code",
    "output_dir": "./output/",
    "log_dir": "./logs/",
    "temp_dir": "./temp/",
    "generated_time": "",
    "GLOBAL_PATHS": "",
    "KEY_VARIABLES_CHECK": "",
    "SAMPLE_FILTER": "* 无样本筛选",
    "WINSORIZE": "* 无缩尾处理",
    "VARIABLE_CONSTRUCTION": "* 无额外变量构造",
    "VARIABLE_LABELS": "* 无变量标签",
    "REGRESSION_METHOD": "reghdfe",
    "BASE_FE_OPTIONS": "absorb({time_id}) vce(cluster {cluster})",
    "FULL_FE_OPTIONS": "absorb({time_id} {fe_vars}) vce(cluster {cluster})",
    "ALTERNATIVE_Y": "",
    "FE_MODELS": "",
    "ESTTAB_MODELS": "m1 m2",
    "ESTTAB_OPTIONS": "mtitle(\"模型1\" \"模型2\")",
    "JSON_EXPORT": "",
    # 更多占位符将在需要时添加
}

# ============================================================
# 核心函数
# ============================================================

def validate_params(params, required_fields):
    """校验参数完整性"""
    missing = [f for f in required_fields if f not in params or params[f] is None]
    if missing:
        raise ValueError(f"缺少必要参数: {missing}")

def generate_do_file(template_name, params, output_path=None):
    """生成 do 文件"""
    if template_name not in TEMPLATES:
        raise ValueError(f"未知模板: {template_name}")

    template = TEMPLATES[template_name]

    # 合并默认参数和用户参数
    from datetime import datetime
    final_params = PLACEHOLDER_DEFAULTS.copy()
    final_params["generated_time"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    final_params.update(params)

    # 替换占位符（使用 {} 格式）
    content = template
    for key, value in final_params.items():
        content = content.replace("{" + key + "}", str(value) if value else "")

    # 写入文件
    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

    return content

def list_templates():
    """列出所有模板"""
    print("可用模板:")
    print("-" * 40)
    for name, template in TEMPLATES.items():
        # 提取描述
        lines = template.strip().split('\n')
        desc = lines[0] if lines else name
        print(f"  {name}: {desc[:50]}...")

def get_template_info(template_name):
    """获取模板详细信息"""
    if template_name not in TEMPLATES:
        return None

    template = TEMPLATES[template_name]

    # 提取占位符
    import re
    placeholders = re.findall(r'\{(\w+)\}', template)

    return {
        "name": template_name,
        "placeholders": list(set(placeholders)),
        "lines": len(template.split('\n')),
    }

# ============================================================
# CLI 入口
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Template Generator - do 文件模板生成器")
    parser.add_argument("--list", action="store_true", help="列出所有模板")
    parser.add_argument("--info", type=str, help="获取模板详细信息")
    parser.add_argument("--generate", type=str, help="生成 do 文件")
    parser.add_argument("--params", type=str, help="模板参数 (JSON)")
    parser.add_argument("--output", type=str, help="输出文件路径")

    args = parser.parse_args()

    if args.list:
        list_templates()

    elif args.info:
        info = get_template_info(args.info)
        if info:
            print(json.dumps(info, indent=2))
        else:
            print(f"模板不存在: {args.info}")

    elif args.generate:
        params = json.loads(args.params) if args.params else {}
        output = args.output or f"./output/{args.generate}.do"
        content = generate_do_file(args.generate, params, output)
        print(f"do 文件已生成: {output}")

    else:
        parser.print_help()

if __name__ == "__main__":
    main()