# 设计规则索引

> **根据研究设计类型选择合适的模块组合**

---

## 研究设计类型映射表

| 设计类型 | 适用场景 | 模块组合 |
|----------|----------|----------|
| `panel` | 普通面板回归，无明确政策冲击 | 00→01→02→03→04→05 |
| `did` | 政策冲击研究，准自然实验 | 00→01→06→08→11→12→03→04→05 |
| `iv` | 内生性问题，有工具变量 | 00→01→02→09→03→04→05 |
| `heckman` | 样本选择偏误问题 | 00→01→02→10→03 |
| `psm` | 处理组与对照组不平衡 | 00→01→07→02→03 |
| `psm-did` | PSM + DID 组合 | 00→01→07→06→08→12 |

---

## 规则详情

### 规则一：普通面板相关研究

**触发关键词**：面板回归、相关性分析、影响因素、普通OLS

**执行顺序**：
```
00_data_audit → 01_variable_prep → 02_baseline → 03_robustness → 04_mechanism → 05_heterogeneity
```

**说明**：
- 适用于研究 X 对 Y 的影响
- 无明确政策冲击或内生性问题
- 使用 reghdfe 进行回归

---

### 规则二：政策冲击 / 准自然实验

**触发关键词**：政策评估、试点政策、双重差分、DID、准自然实验

**执行顺序**：
```
00_data_audit → 01_variable_prep → 06_did → 08_parallel_trend → 11_event_study → 12_placebo → 03_robustness → 04_mechanism → 05_heterogeneity
```

**说明**：
- 有明确的政策冲击时点
- 有处理组和对照组划分
- 需要检验平行趋势假设
- 需要做安慰剂检验

---

### 规则三：强内生性风险

**触发关键词**：工具变量、内生性、2SLS、IV回归

**执行顺序**：
```
00_data_audit → 01_variable_prep → 02_baseline → 09_iv_2sls → 03_robustness → 04_mechanism → 05_heterogeneity
```

**说明**：
- X 可能存在内生性问题
- 有合适的工具变量
- 先做基准回归，再用 IV 验证

---

### 规则四：样本选择偏误

**触发关键词**：样本选择、Heckman、选择偏误、可见性问题

**执行顺序**：
```
00_data_audit → 01_variable_prep → 02_baseline → 10_heckman → 03_robustness
```

**说明**：
- 样本可能存在选择性问题
- 需要使用 Heckman 两步法修正

---

### 规则五：处理组与对照组不平衡

**触发关键词**：倾向得分匹配、PSM、匹配、选择性偏差

**执行顺序**：
```
00_data_audit → 01_variable_prep → 07_psm → 02_baseline → 03_robustness
```

**说明**：
- 处理组与对照组特征差异较大
- 需要先匹配再回归
- 匹配后做平衡性检验

---

### 规则六：PSM-DID 组合

**触发关键词**：PSM-DID、匹配+差分、组合方法

**执行顺序**：
```
00_data_audit → 01_variable_prep → 07_psm → 06_did → 08_parallel_trend → 12_placebo
```

**说明**：
- 既需要匹配解决样本不平衡
- 又需要 DID 识别政策效应
- 双重检验增强稳健性

---

## 模块说明

### 必备模块

| 模块 | 用途 | 输出 |
|------|------|------|
| `00_data_audit` | 数据结构审计 | `logs/data_audit.log` |
| `01_variable_prep` | 变量清洗、构造 | `output/analysis_prepared.dta` |
| `02_baseline` | 基准回归 | `output/baseline_results.rtf` |
| `03_robustness` | 稳健性检验 | `output/robustness_results.rtf` |
| `04_mechanism` | 机制检验 | `output/mechanism_results.rtf` |
| `05_heterogeneity` | 异质性分析 | `output/heterogeneity_results.rtf` |

### 识别增强模块

| 模块 | 用途 | 输出 |
|------|------|------|
| `06_did` | 双重差分 | `output/did_results.rtf` |
| `07_psm` | 倾向得分匹配 | 匹配后数据集 |
| `08_parallel_trend` | 平行趋势检验 | 平行趋势图 |
| `09_iv_2sls` | 工具变量回归 | `output/iv_results.rtf` |
| `10_heckman` | Heckman 选择模型 | Heckman 结果 |
| `11_event_study` | 事件研究 | 动态效应图 |
| `12_placebo` | 安慰剂检验 | `output/placebo_results.rtf` |

---

## 如何选择

**选择流程图**：

```
开始
  │
  ├─→ 是否有政策冲击？
  │     └─→ YES → DID (规则二)
  │     └─→ NO → 继续
  │
  ├─→ 是否有内生性风险？
  │     └─→ YES → IV (规则三)
  │     └─→ NO → 继续
  │
  ├─→ 是否有样本选择偏误？
  │     └─→ YES → Heckman (规则四)
  │     └─→ NO → 继续
  │
  ├─→ 处理组与对照组是否不平衡？
  │     └─→ YES → PSM (规则五)
  │     └─→ NO → panel (规则一)
  │
结束
```

---

## CLI 使用示例

```bash
# 普通面板
python workflow_executor.py --design panel --params '{"y":"roa","x":"digt"}'

# DID
python workflow_executor.py --design did --params '{"y":"roa","treat":"digt>0","post":"year>=2018"}'

# IV
python workflow_executor.py --design iv --params '{"y":"roa","x":"digt","iv":"iv_var"}'

# PSM
python workflow_executor.py --design psm --params '{"y":"roa","treat":"digt>0"}'

# PSM-DID
python workflow_executor.py --design psm-did --params '{"y":"roa","treat":"digt>0","post":"year>=2018"}'
```

---

## 参数说明

每种设计类型需要不同的参数：

### panel
- `y`: 因变量（必填）
- `x`: 自变量（必填）
- `controls`: 控制变量
- `panel_id`: 面板个体 ID
- `time_id`: 时间 ID
- `cluster`: 聚类层级

### did
- `y`: 因变量
- `treat`: 处理组定义
- `post`: 政策时点定义
- `controls`: 控制变量
- `panel_id`, `time_id`, `cluster`

### iv
- `y`, `x`, `iv`（工具变量）
- `controls`, `panel_id`, `time_id`, `cluster`

### psm
- `y`, `treat`
- `psm_controls`（匹配变量）
- `controls`

---

## 注意事项

1. **不要跳步**：必须先执行 00 和 01，再做回归
2. **区分结果类型**：baseline ≠ robustness ≠ exploratory
3. **记录所有模型**：不因结果不显著而省略
4. **导出传统 do 文件**：workflow 成功后务必导出