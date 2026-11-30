# 结果与讨论章节写作

产出 Results 与 Discussion 两节，数字全部可回原始表格。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `results.md`：Results 节，句尾带 `[T1]`/`[F2]`
- `discussion.md`：Discussion 节，含机制、文献对比、局限
- `numbers_check.csv`：`value,unit,claim_sentence,source_table,source_cell`
- `claim_ledger.md`：解释句与数据/文献绑定关系
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
