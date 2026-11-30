# 开题报告与研究计划书

产出问题明确、方法可行、进度与风险成表的开题报告。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `proposal_report.md`：背景/综述/问题/目标/内容/方法/可行性/进度/预期成果
- `timeline.csv`：`milestone,start,end,deliverable,dependency,risk_id`
- `risk_register.csv`：`risk_id,description,probability,impact,mitigation,trigger`
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
