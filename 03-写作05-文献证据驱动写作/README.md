# 文献证据驱动写作

基于给定文献写出每句有出处、无出处即标注的正文。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `draft.md`：正文，论断句尾挂 `[E012]`
- `evidence_matrix.csv`：`evidence_id,claim,paper,locator,quote,strength,claim_type`
- `gaps.md`：无支撑论点与弱证据清单
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
