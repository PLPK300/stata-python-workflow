* ============================================================
* 06_DID.do - 双重差分分析模板
* 占位符: ${y}, ${treat}, ${post}, ${controls}, ${panel_id}, ${time_id}
* ============================================================

set more off, permanently

global ROOT "${ROOT}"
global OUTPUT "${output_dir}"

cap log close
log using "${ROOT}/logs/did.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "双重差分分析"
di "============================================"

* ============================================================
* DID 变量构造
* ============================================================
di ""
di ">>> DID 变量定义"

gen did = ${treat} * ${post}
label var did "DID交互项"

di "处理组分布:"
tab ${treat}, missing

di "政策前后分布:"
tab ${post}, missing

di "DID分布:"
tab did, missing

* ============================================================
* 基础 DID 回归
* ============================================================
di ""
di ">>> DID 基础回归"

reghdfe ${y} did ${controls}, absorb(${time_id}) vce(cluster ${panel_id})
estimates store d1

* ============================================================
* 加入固定效应
* ============================================================
di ""
di ">>> DID + 行业FE"

reghdfe ${y} did ${controls}, absorb(${time_id} ${fe_vars}) vce(cluster ${panel_id})
estimates store d2

di ""
di ">>> DID + 双向FE"

reghdfe ${y} did ${controls}, absorb(${panel_id} ${time_id}) vce(cluster ${panel_id})
estimates store d3

* ============================================================
* 导出结果
* ============================================================
esttab d1 d2 d3 using "${OUTPUT}/did_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap mtitle("DID(1)" "DID+行业(2)" "DID+双向(3)")

di "DID结果已导出"

log close