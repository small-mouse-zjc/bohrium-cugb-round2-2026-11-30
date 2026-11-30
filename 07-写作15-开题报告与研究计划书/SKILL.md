---
name: thesis-proposal-planner
description: 撰写开题报告：选题背景、文献综述矩阵、研究问题、方法与可行性、进度时间轴与风险登记，输出报告正文、里程碑表与风险表。
---

# 开题报告与研究计划书

## 1. 用途

产出问题明确、方法可行、进度与风险成表的开题报告。

不适用于：基金预算、论文全文、实验操作手册。

## 2. 触发

要求撰写开题报告、研究计划书或学位论文开题材料。

不触发：仅要求写综述单节或答辩 PPT。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：学科、研究周期、字数、评审要求
- 已有文献与预实验材料

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `proposal_report.md` | 背景/综述/问题/目标/内容/方法/可行性/进度/预期成果 |
| `timeline.csv` | `milestone,start,end,deliverable,dependency,risk_id` |
| `risk_register.csv` | `risk_id,description,probability,impact,mitigation,trigger` |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **建综述矩阵**：文献按「对象/方法/结论/局限」四列写 `/app/work/lit_matrix.csv`，综述段落仅从矩阵取用。
2. **收敛研究问题**：从局限列收敛 1 个主问题与 2 个支撑问题。
3. **写方法与可行性**：每项研究内容配方法、数据来源与所需条件；不可得条件写为协调事项。
4. **排进度与风险**：按 `task.md` 周期排里程碑，每行对应可交付物；每个风险给触发条件与预案。
5. **验收**：核对时间轴总长、依赖无环、风险 id 双向引用一致。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 综述矩阵覆盖 | = 1.00 | 综述引用文献均在 `lit_matrix.csv` 有行 |
| 问题唯一 | = 1.00 | 正文仅一个主研究问题 |
| 时间轴闭合 | = 1.00 | 起止连续、依赖无环、每行有 `deliverable` |
| 风险双向引用 | = 1.00 | 风险与时间轴互相引用无遗漏 |

约束：

- 综述按主题归并，不逐篇罗列。
- 里程碑必须对应可交付物。
- 风险必须含触发条件。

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
