# 科研图表解析

将给定图表读取为可复算的结构化数据，并给出每条读数的图上定位。

## 调用

1. 读 `/input/case.json` 与 `/input/task.md`，确认 `output_contract`。
2. 按 `SKILL.md` 第 5 节 6 个步骤执行，产物写入 `/app/output/`。
3. 运行 `python scripts/selfcheck.py --out /app/output` 核对完整性。
4. 写 `result.json`，`status` 与 `uncertainties` 如实填写。

## 产物

- `figures.json`：`figure_id,type,panels,axes[],series[],annotations[],confidence`
- `chart_data.csv`：`figure_id,panel,series,x,y,unit,err,read_method`
- `table_data.csv`：`table_id,page,row,col,value,unit,source_cell`
- `evidence.json`：`figure_id,panel,bbox` 或 `axis_tick_range`；`table_id,cell`
- `reading_report.md`：每图读数说明、原表转录说明、低置信条目与缺口清单
- `result.json`：`case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties`
