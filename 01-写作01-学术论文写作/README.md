# 学术论文写作

将给定研究材料写成结构完整、逐段可回溯的论文初稿。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `manuscript.md`：正文，段落号 `[§3.2-P04]`
- `source_map.csv`：`para_id,target_section,claim,source_type,source_locator,verbatim`
- `figures_table.csv`：`id,type,caption,data_source,referred_in_para`
- `open_questions.md`：材料缺口、冲突数值、待确认表述
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
