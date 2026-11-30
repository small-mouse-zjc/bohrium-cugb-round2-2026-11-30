# 学术翻译与双语写作

产出段落级双语对照，术语全篇统一，每段译文可回指原文。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 6 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `bilingual.json`：`id/page/section/source/target/terms/status/basis/risk`
- `bilingual.md`：`[P0001] p.2 §Results` 原文与译文交叠
- `translation.md`：`output_contract` 要求纯译文时输出，逐段仅译文，段号与原文一致
- `diff.md`：`output_contract` 要求带修订标记时输出：`para_id,原句,改句,理由`
- `glossary.csv`：`source,translation,pos,occurrences,paragraph_ids,lock`
- `qc.json`：四项比率与违规明细
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
