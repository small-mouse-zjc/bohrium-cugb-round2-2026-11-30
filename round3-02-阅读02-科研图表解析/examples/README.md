# 最小调用示例

> 本目录内容为**接口示例**，不是任何正式案例的答案。

## 输入形态

```
/input/
├── case.json      {"case_id": "...", "output_contract": {...}}
├── task.md        任务说明（体裁、字数、对象、格式）
└── materials/     材料本体：PDF / DOCX / XLSX / CSV / 图片
```

示例场景：一张趋势图 PNG + 一张 before/after 数据表；要求读出轴/单位/数值

## 调用

```bash
python scripts/run.py --input /input --out /app/output --work /app/work
python scripts/selfcheck.py --out /app/output
```

## 预期输出

`figures.json`, `chart_data.csv`, `table_data.csv`, `evidence.json`, `reading_report.md`, `revision_log.md`, `material_index.csv`, `result.json`（字段定义见 `SKILL.md` 第 4 节）

`result.json` 的 `case_id` 取自输入，`status` 反映真实完成度；示例输出不会被提交为正式结果。
