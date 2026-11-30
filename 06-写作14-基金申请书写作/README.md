# 基金申请书写作

产出结构合规、指标可考核、创新点有差异说明的申请书正文。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `proposal.md`：立项依据/科学问题/研究内容/技术路线/创新点/预期成果/可行性/预算说明
- `objectives.csv`：`objective_id,content,metric,target_value,verification`
- `innovation_check.md`：创新点与前期成果、已有文献的差异
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
