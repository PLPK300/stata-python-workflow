* ============================================================
* 99_master.do - 主控脚本模板
* 占位符: ${ROOT}, ${DATA}, ${y}, ${x}, ${controls}
* ============================================================

set more off, permanently

* --- 全局路径 ---
global ROOT "${ROOT}"
global DATA "${ROOT}/${DATA}"
global OUTPUT "${output_dir}"
global LOGS "${log_dir}"
global TEMP "${temp_dir}"

cap mkdir "${OUTPUT}"
cap mkdir "${LOGS}"
cap mkdir "${TEMP}"

* --- 全局变量 ---
global Y "${y}"
global X "${x}"
global CONTROLS "${controls}"
global PANEL_ID "${panel_id}"
global TIME_ID "${time_id}"
global CLUSTER "${cluster}"

* --- 执行顺序 ---
${execution_sequence}

di ""
di "============================================"
di "全部完成！"
di "============================================"