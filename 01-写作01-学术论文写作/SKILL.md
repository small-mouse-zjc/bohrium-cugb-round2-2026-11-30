---
name: manuscript-imrad-builder
description: 按 IMRaD 结构将研究材料写成中文学术论文初稿，逐段挂来源定位与图表引用，输出稿件、来源映射表与待确认清单。
---

# 学术论文写作

## 1. 用途

将给定研究材料写成结构完整、逐段可回溯的论文初稿。

不适用于：摘要单写、语病润色、投稿信、基金申请书、开题报告。

## 2. 触发

输入含研究数据、表格、图或草稿段落，要求产出论文全文或完整章节。

不触发：仅要求改写句子、查重、翻译。

## 3. 输入

- `/input/case.json`：`case_id`、材料清单、`output_contract`
- `/input/task.md`：体裁、期刊风格、字数区间、必备章节
- 材料本体：PDF / CSV / 图片 / 段落，须逐项读取

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `manuscript.md` | 正文，段落号 `[§3.2-P04]` |
| `source_map.csv` | `para_id,target_section,claim,source_type,source_locator,verbatim` |
| `figures_table.csv` | `id,type,caption,data_source,referred_in_para` |
| `open_questions.md` | 材料缺口、冲突数值、待确认表述 |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **读材料建事实底账**：读 `/input/case.json` 与 `task.md`，列出材料内全部数字、术语、图表编号、引用标记，写 `/app/work/facts.csv`（`fact_id,value,unit,source_locator`）。材料未提供的内容记入 `open_questions.md`，不补写。
2. **定结构**：按 `task.md` 写 `/app/work/outline.md`，每小节一行并标注所用 `fact_id`；无事实支撑的小节标注「材料未提供」。
3. **逐节起草**：一次一节，写完即写盘 `manuscript.md`。段尾标 `[§x.y-Pnn]`；段内每个数字须能在 `facts.csv` 找到同值同单位记录。
4. **回填来源映射**：每段在 `source_map.csv` 写一行，`verbatim` 为该段依据的原文逐字摘录（≤80 字）。
5. **验收**：按第 6 节逐项核对；不过项先修，修不动降 `status=partial` 并写入 `uncertainties`。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 数字一致性 | = 1.00 | 正文数字与 `facts.csv` 同值同单位的比例 |
| 段落可回溯 | ≥ 0.95 | 有正文段落中 `source_locator` 非空的比例 |
| 结构覆盖 | = 1.00 | `task.md` 要求小节均存在且非空 |
| 图表闭环 | = 1.00 | `figures_table.csv` 每个 id 被正文引用，正文引用均在表内 |

约束：

- 正文数字一律保留材料原始精度，不做二次舍入。
- 不得写入材料中不存在的数值、样本量或文献。
- `output_contract` 与本节冲突时以 `output_contract` 为准。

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
