# 文献文档解析

将学术 PDF 转为结构完整、可回指页码区块的结构化数据。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `doc.json`：`meta/sections[]/blocks[]/tables[]/figures[]/equations[]/refs[]`
- `blocks.jsonl`：`block_id,type,page,bbox,order,text,ocr`
- `parse_report.md`：页数、字符统计、双栏处理、失败页与原因
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
