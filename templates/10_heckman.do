* ============================================================
* 10_Heckman.do - Heckman 选择模型模板
* 占位符: ${y}, ${selection_var}, ${controls}
* ============================================================

set more off, permanently

global ROOT "${ROOT}"
global OUTPUT "${output_dir}"

cap log close
log using "${ROOT}/logs/heckman.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "Heckman 选择模型"
di "============================================"

* ============================================================
* 选择方程
* ============================================================
${selection_equation}

* ============================================================
* Heckman 两步法
* ============================================================
${heckman_twostep}

log close