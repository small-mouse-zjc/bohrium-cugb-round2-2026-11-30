# 科研成果转化写作

将学术成果降维为产业可读材料，不夸大、不越界。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `translation_brief.md`：价值主张/技术要点/场景/成熟度/IP/合作方式
- `claim_evidence.csv`：`claim_id,public_claim,paper_sentence,locator,confidence,extrapolation`
- `boundaries.md`：实验条件、样本范围与未验证部分
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
