---
name: evidence-driven-writer
description: 按断言—证据—强度三列写作，每句论断挂文献定位，缺证据句降级为待确认，输出正文、证据矩阵与缺口表。
---

# 文献证据驱动写作

## 1. 用途

基于给定文献写出每句有出处、无出处即标注的正文。

不适用于：无文献输入的扩写、纯润色、翻译、图表解析。

## 2. 触发

输入含文献材料，要求写综述、引言或讨论，并强调可核查。

不触发：输入未提供文献，或仅要求改写已有段落。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：主题、体裁、字数、必备论点
- 文献本体：PDF / 文本 / 摘要集，逐篇记页码或段落号

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `draft.md` | 正文，论断句尾挂 `[E012]` |
| `evidence_matrix.csv` | `evidence_id,claim,paper,locator,quote,strength,claim_type` |
| `gaps.md` | 无支撑论点与弱证据清单 |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **建证据库**：通读文献，抽取可引用事实句，`quote` 逐字摘录原文（≤100 字），`locator` 精确到页/段/图表。
2. **列论点清单**：按 `task.md` 拆 5–12 个论点，标 `claim_type`（事实/机制/对比/推测）。
3. **一句一挂**：每个论断句挂一个主证据；无证据的句子改为「本材料未涉及」并记入 `gaps.md`。
4. **标强度**：`strength` 取 strong（直接实验）/medium（间接或跨领域）/weak（单篇或综述转述）；weak 在正文加限定词。
5. **验收**：随机抽 10 句回查 `quote` 是否确在原文；写 `result.json`。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 论断挂证据率 | ≥ 0.95 | 陈述句带 `[E###]` 的比例 |
| 引文可核 | = 1.00 | 每行 `quote` 非空且 ≥8 字，`locator` 非空 |
| 缺口显式 | = 1.00 | 无证据论点全部出现在 `gaps.md` |
| 推测标注 | = 1.00 | `claim_type=推测` 的论点在正文带限定措辞 |

约束：

- 不得引用输入材料以外的文献。
- `quote` 必须为原文逐字摘录，不得概括。
- 缺口不得改写为结论。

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
