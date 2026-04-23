* ============================================================
* 02_基准回归.do - Baseline 回归分析模板
* 占位符: ${y}, ${x}, ${controls}, ${panel_id}, ${time_id}, ${cluster}, ${fe_vars}
* ============================================================

set more off, permanently

global ROOT "${ROOT}"
global DATA "${ROOT}/${DATA}"
global OUTPUT "${output_dir}"

cap log close
log using "${ROOT}/logs/baseline_regression.log", replace text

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
di ">>> 模型1: 仅核心变量 + 年份FE"

reghdfe ${y} ${x}, absorb(${time_id}) vce(cluster ${cluster})
estimates store m1

* ============================================================
* 模型 2: 加入控制变量
* ============================================================
di ""
di ">>> 模型2: 加入控制变量 + 年份/行业FE"

reghdfe ${y} ${x} ${controls}, absorb(${time_id} ${fe_vars}) vce(cluster ${cluster})
estimates store m2

* ============================================================
* 模型 3-4: 替代因变量（如有）
* ============================================================
${alternative_y}

* ============================================================
* 模型 5-6: 固定效应模型
* ============================================================
di ""
di ">>> 模型5: 企业固定效应"

areg ${y} ${x} ${controls}, absorb(${panel_id}) vce(cluster ${cluster})
estimates store m5

di ""
di ">>> 模型6: 双向固定效应"

reghdfe ${y} ${x} ${controls}, absorb(${panel_id} ${time_id}) vce(cluster ${cluster})
estimates store m6

* ============================================================
* 导出结果
* ============================================================
esttab m1 m2 m5 m6 using "${OUTPUT}/baseline_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap mtitle("基础(1)" "+控制(2)" "FE(5)" "双向FE(6)")

di "基准回归结果已导出: ${OUTPUT}/baseline_results.rtf"

log close