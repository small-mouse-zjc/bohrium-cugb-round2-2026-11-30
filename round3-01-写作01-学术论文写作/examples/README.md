# 最小调用示例

> 本目录内容为**接口示例**，不是任何正式案例的答案。

## 输入形态

```
/input/
├── case.json      {"case_id": "...", "output_contract": {...}}
├── task.md        任务说明（体裁、字数、对象、格式）
└── materials/     材料本体：PDF / DOCX / XLSX / CSV / 图片
```

示例场景：一份含方法段、结果段与一张表的研究记录；要求写 IMRaD 中文初稿

## 调用

```bash
python scripts/run.py --input /input --out /app/output --work /app/work
python scripts/selfcheck.py --out /app/output
```

## 预期输出

`manuscript.md`, `source_map.csv`, `figures_table.csv`, `open_questions.md`, `revision_log.md`, `facts.csv`, `material_index.csv`, `result.json`（字段定义见 `SKILL.md` 第 4 节）

`result.json` 的 `case_id` 取自输入，`status` 反映真实完成度；示例输出不会被提交为正式结果。
