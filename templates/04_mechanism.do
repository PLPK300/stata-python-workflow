* ============================================================
* 04_机制检验.do - Mechanism 分析模板
* 占位符: ${y}, ${x}, ${mechanism_vars}, ${controls}
* ============================================================

set more off, permanently

global ROOT "${ROOT}"
global OUTPUT "${output_dir}"

cap log close
log using "${ROOT}/logs/mechanism.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "机制检验"
di "============================================"

* ============================================================
* 机制变量检验
* ============================================================
${mechanism_tests}

* ============================================================
* 导出结果
* ============================================================
esttab ${mechanism_models} using "${OUTPUT}/mechanism_results.rtf", replace ///
    b(%9.3f) se(%9.3f) star(* 0.1 ** 0.05 *** 0.01) ///
    ar2 nogap ${mechanism_options}

log close