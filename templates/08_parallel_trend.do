* ============================================================
* 08_平行趋势检验.do - 平行趋势检验模板
* 占位符: ${y}, ${treat}, ${event_time}, ${controls}
* ============================================================

set more off, permanently

global ROOT "${ROOT}"
global OUTPUT "${output_dir}"

cap log close
log using "${ROOT}/logs/parallel_trend.log", replace text

use "${OUTPUT}/analysis_prepared.dta", clear

di "============================================"
di "平行趋势检验"
di "============================================"

* ============================================================
* 事件研究图
* ============================================================
${event_study}

log close