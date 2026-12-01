# 最小调用示例

> 本目录内容为**接口示例**，不是任何正式案例的答案。

## 输入形态

```
/input/
├── case.json      {"case_id": "...", "output_contract": {...}}
├── task.md        任务说明（体裁、字数、对象、格式）
└── materials/     材料本体：PDF / DOCX / XLSX / CSV / 图片
```

示例场景：一篇双栏 PDF 论文；要求重建章节树与块流

## 调用

```bash
python scripts/run.py --input /input --out /app/output --work /app/work
python scripts/selfcheck.py --out /app/output
```

## 预期输出

`doc.json`, `blocks.jsonl`, `parse_report.md`, `revision_log.md`, `material_index.csv`, `result.json`（字段定义见 `SKILL.md` 第 4 节）

`result.json` 的 `case_id` 取自输入，`status` 反映真实完成度；示例输出不会被提交为正式结果。
