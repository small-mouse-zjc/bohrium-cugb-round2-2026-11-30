# 思维导图

产出可打开、可编辑、逐节点有证据的思维导图。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 5 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `mindmap.mmd`：Mermaid mindmap 源
- `mindmap.json`：`id,parent,label,level,evidence_locator,node_type`
- `mindmap.png`：实际渲染的预览图；不可渲染时同时给 `mindmap.svg`
- `node_evidence.csv`：`node_id,label,source_locator,quote`
- `revision_log.md`：`item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
