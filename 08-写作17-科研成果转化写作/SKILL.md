---
name: research-translation-writer
description: 将论文成果改写为面向产业的转化材料：技术要点、应用场景、成熟度、知识产权与合作方式，主张回指论文原句并标注不可外推边界。
---

# 科研成果转化写作

## 1. 用途

将学术成果降维为产业可读材料，不夸大、不越界。

不适用于：论文撰写、专利撰写、财务测算。

## 2. 触发

要求将论文或成果写为技术转化说明、成果推介、产业化材料。

不触发：仅要求写摘要或翻译。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：目标读者、篇幅、披露边界
- 论文与补充材料

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `translation_brief.md` | 价值主张/技术要点/场景/成熟度/IP/合作方式 |
| `claim_evidence.csv` | `claim_id,public_claim,paper_sentence,locator,confidence,extrapolation` |
| `boundaries.md` | 实验条件、样本范围与未验证部分 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

1. **抽技术内核**：抽取 3–5 条技术要点，每条标注材料、尺度与适用条件。
2. **写价值主张**：句式：为〔谁〕在〔场景〕解决〔什么〕，当前受限于〔怎样〕。
3. **降维改写**：每条公开主张对应论文原句，仅更换语域，不增事实。
4. **标成熟度**：按 TRL 1–9 定级并写明依据（实验室/中试/现场）。
5. **划边界**：论文标注的验证条件全部转为边界条目。

完成后运行 `python scripts/selfcheck.py --out /app/output`；退出码 2 时按输出补齐。环境无 python 时按第 6 节人工逐项核对。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 主张可回溯 | = 1.00 | `paper_sentence` 在原文逐字存在 |
| 越界标注 | = 1.00 | `extrapolation=true` 的主张在正文带限定语 |
| 边界覆盖 | = 1.00 | 论文实验条件均出现在 `boundaries.md` |
| 禁用词 | = 1.00 | 不含颠覆/革命性/填补空白/国际领先 |

约束：

- 实验室结果不得表述为可量产。
- IP 信息缺失记 `not_disclosed`，不虚构。
- 技术描述不用营销语。

## 7. 状态与边界

`status` 只能取四值：

- `success`：全部产物齐全且过验收
- `partial`：产物可用但存在未过项，`uncertainties` 逐条写明缺什么、差多少
- `cannot_determine`：材料本身不可用（无文字层、无图、乱码、缺 `case.json` 指定字段）
- `rejected`：`output_contract` 无法满足

预算 64 次请求 / 900 秒 / 单响 16384 tokens。每完成一件产物立即写盘。剩余请求少于 8 次时停止扩写，进入验收并写 `result.json`。
