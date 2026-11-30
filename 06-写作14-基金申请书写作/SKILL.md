---
name: grant-proposal-writer
description: 按基金评审结构写申请书：科学问题、研究内容、技术路线、创新点、预期成果与可行性，指标可考核，创新点附差异说明。
---

# 基金申请书写作

## 1. 用途

产出结构合规、指标可考核、创新点有差异说明的申请书正文。

不适用于：论文全文、答辩 PPT、预算明细精算。

## 2. 触发

要求撰写基金申请书、项目建议书或课题申报书。

不触发：仅要求写研究计划单节或仅要求改格式。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：申请类别、资助强度、字数、评审关注点
- 前期基础材料：论文、数据、专利

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `proposal.md` | 立项依据/科学问题/研究目标/研究内容/技术路线/创新点/研究基础与可行性/预期成果/预算说明 |
| `elements_map.csv` | `element,section,para_id,evidence_id,gap`：七要素—段落—证据三级对应 |
| `objectives.csv` | `objective_id,content,metric,target_value,verification` |
| `innovation_check.md` | 创新点与前期成果、已有文献的差异 |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **锁定科学问题**：用一句写出未知对象、过程与尺度；写不出则回材料补充。
2. **拆研究内容**：列 3–4 项内容，每项配 1–2 个指标，`target_value` 为数值或可判定状态。
3. **写技术路线**：按「输入—方法—产出—判据」逐步写，标关键节点与备选方案。
4. **创新点去重**：每个创新点写「与 X 的区别」一句；无差异的降为工作内容。
5. **七要素对照**：按立项依据、科学问题、研究目标、研究内容、技术路线、创新点、研究基础与可行性逐项填 `elements_map.csv`，每行指到具体段落与证据；材料未提供的证据列记 `gap`。
6. **验收**：核对要素表、指标表与正文三者数值一致；预算说明与任务量匹配。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 要素齐全 | = 1.00 | 七要素均在 `elements_map.csv` 有行且 `para_id` 指向非空段落 |
| 指标可考核 | = 1.00 | `metric` 与 `target_value` 均非空且可判定 |
| 正文指标一致 | = 1.00 | 正文指标值与 `objectives.csv` 相同 |
| 创新点差异句 | = 1.00 | 每个创新点在 `innovation_check.md` 有区别说明 |
| 依据可回溯 | ≥ 0.90 | 立论句挂 `[R###]` 或前期成果编号的比例 |

约束：

- 不使用首次、国际领先、填补空白等无差异表述。
- 指标不写显著提升等不可判定措辞。
- 预算说明与研究内容逐项对应。
- 申请人身份、依托单位与前期成果材料未提供时记 `not_provided`，不得虚构。
- 「已完成」与「拟开展」分列，不混写。

## 7. 状态与边界

`status` 只能取四值：

- `success`：全部产物齐全且过验收
- `partial`：产物可用但存在未过项，`uncertainties` 逐条写明缺什么、差多少
- `cannot_determine`：材料本身不可用（无文字层、无图、乱码、缺 `case.json` 指定字段）
- `rejected`：`output_contract` 无法满足

硬性边界：

- `/app/output/result.json` 任何情况下都必须存在，含 `case_id`、`output_contract` 全部键、`status`、`artifacts`、`uncertainties`。某项产物缺失时对应键置 `null` 并在 `uncertainties` 写明原因，不得留空文件、不得事后才创建。
- 产物为 `.docx` / `.pptx` / `.drawio` / `.mmd` 等可编辑格式时，须同时输出同名 `.png` 或 `.pdf` 实际渲染预览；无法渲染时写入 `uncertainties` 并将 `status` 降为 `partial`。
- 预算 64 次请求 / 900 秒 / 单响 16384 tokens。每完成一件产物立即写盘。剩余请求少于 8 次时停止扩写，进入验收并写 `result.json`。
