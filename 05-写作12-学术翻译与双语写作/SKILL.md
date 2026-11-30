---
name: glossary-locked-bilingual
description: 将文献切为稳定编号段落，锁定术语表后逐段翻译，输出段落级双语对照与术语一致率、覆盖率、数字保真率的质检结果。
---

# 学术翻译与双语写作

## 1. 用途

产出段落级双语对照，术语全篇统一，每段译文可回指原文。

不适用于：单词查询、短句翻译、非文献文本、改写与摘要。

## 2. 触发

输入为论文或文献，要求翻译，并关注术语统一、不漏段、可核对。

不触发：输入为单词、短句、合同、邮件、新闻。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`、可选 `glossary_seed`
- `/input/task.md`：目标语言、术语要求、段落范围
- 原文：PDF / 文本；无文字层时报告并终止翻译

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `bilingual.json` | `id/page/section/source/target/terms/status/basis/risk` |
| `bilingual.md` | `[P0001] p.2 §Results` 原文与译文交叠 |
| `translation.md` | `output_contract` 要求纯译文时输出，逐段仅译文，段号与原文一致 |
| `diff.md` | `output_contract` 要求带修订标记时输出：`para_id,原句,改句,理由` |
| `glossary.csv` | `source,translation,pos,occurrences,paragraph_ids,lock` |
| `qc.json` | 四项比率与违规明细 |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **切段编号**：按原文段落切分，`P0001` 递增且译后不重排；记录 `page` 与 `section`。每页字符数低于 50 判定无文字层，`status=cannot_determine`。
2. **锁定术语**：抽取重复出现与领域专有名词短语，每项给唯一译名并置 `lock=locked`；同一源词只允许一个译名。
3. **逐段翻译**：按 id 顺序每批 6–10 段，携带术语表与上批末 2 段；每段给出 `target/basis/status`。
4. **保留原样**：数字与单位、公式、图表编号、引文标记原位保留。
5. **派生三形态**：由 `bilingual.json` 派生 `translation.md`（逐段纯译文）与 `diff.md`（逐段原句/改句/理由），三种形态同时齐备，供 `output_contract` 选用。
6. **质检**：计算四项比率并写 `qc.json`；不达标先修，修不动降 `partial`。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 段落覆盖率 | ≥ 0.98 | 有非空 `target` 的源段落 / 总段数 |
| 术语一致率 | = 1.00 | 含锁定术语的段落中译文含其译名的比例（中文最长匹配） |
| 数字保真率 | ≥ 0.95 | 源段与译文的（数值+单位）多重集匹配比例 |
| 引用标记保真率 | = 1.00 | `[n]`/`Fig.`/`Table`/`Eq.` 保留比例 |
| 三形态一致 | = 1.00 | `translation.md` 段号与 `bilingual.json` 一致，`diff.md` 覆盖全部改动段 |

约束：

- 锁定译名在全篇逐字复用，含标题、图注、表头。
- 数字不做本地化改写。
- 漏段不得报 `success`。
- `output_contract` 指定形态时以指定形态为主交付，其余两份一并保留。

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
