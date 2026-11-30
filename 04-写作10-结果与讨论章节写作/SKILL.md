---
name: results-discussion-writer
description: 将实验数据写成 Results 与 Discussion 两节：结果仅陈述数据，讨论对齐文献并给出机制与局限，数字逐条可回原始表。
---

# 结果与讨论章节写作

## 1. 用途

产出 Results 与 Discussion 两节，数字全部可回原始表格。

不适用于：方法章节、引言、摘要、审稿回复。

## 2. 触发

输入含实验结果表或图，要求写结果与讨论章节。

不触发：仅要求解释单张图，或仅要求写结论段。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：章节范围、字数、是否要求文献对比
- 实验数据表、图、方法描述

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `results.md` | Results 节，句尾带 `[T1]`/`[F2]` |
| `discussion.md` | Discussion 节，含机制、文献对比、局限 |
| `numbers_check.csv` | `value,unit,claim_sentence,source_table,source_cell` |
| `claim_ledger.md` | 解释句与数据/文献绑定关系 |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **建数据底表**：将原始表逐行抄入 `/app/work/data.csv`，保留原列名与单位；缺值与异常值记录不改数。
2. **写 Results**：按「变量—趋势—统计量」成句，仅陈述数据；每句挂数据出处。
3. **写 Discussion**：按「本研究发现（1 句，不重复数字）—与文献一致或不一致（逐条挂引用）—机制与替代解释（标推断）」三段。
4. **写局限**：局限须指向具体数据、样本或条件。
5. **验收**：`numbers_check.csv` 逐条核对正文数字；`claim_ledger.md` 覆盖讨论各解释句。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| Results 无解释 | = 1.00 | `results.md` 不含说明/表明/因为/可能是 |
| 数字可回表 | = 1.00 | `numbers_check.csv` 每行有 `source_table` 与 `source_cell` |
| 图表闭环 | = 1.00 | 引用图表均存在于材料，且材料图表均被引用 |
| 推断标注 | = 1.00 | 标记为推断的句子带限定措辞 |

约束：

- 相关不写为因果。
- Results 与 Discussion 内容不重复。
- 数字保留原始精度。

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
