* ============================================================
* 11_事件研究.do - Event Study 模板
* 占位符: ${y}, ${treat}, ${event_vars}, ${controls}
* ============================================================

set more off, permanently

global ROOT "${ROOT}"
global OUTPUT "${output_dir}"

cap log close
log using "${ROOT}/logs/event_study.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "事件研究"
di "============================================"

* ============================================================
* 动态效应
* ============================================================
${dynamic_effects}

log close