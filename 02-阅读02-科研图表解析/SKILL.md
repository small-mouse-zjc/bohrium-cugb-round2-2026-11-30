---
name: figure-data-extractor
description: 将论文图表解析为结构化数据：图型、坐标轴与单位、逐点读数、误差与显著性标注，输出可复算 CSV 与逐条定位。
---

# 科研图表解析

## 1. 用途

将给定图表读取为可复算的结构化数据，并给出每条读数的图上定位。

不适用于：图表重绘、美化、图注翻译、论文写作。

## 2. 触发

输入含论文图、表或截图，要求提取数值、趋势、显著性。

不触发：仅要求描述图面外观。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：目标图号、所需字段、精度要求
- 图像本体：PNG / PDF 页，须逐图查看

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `figures.json` | `figure_id,type,panels,axes[],series[],annotations[],confidence` |
| `chart_data.csv` | `figure_id,panel,series,x,y,unit,err,read_method` |
| `evidence.json` | `figure_id,panel,bbox` 或 `axis_tick_range` |
| `reading_report.md` | 每图读数说明与低置信条目原因 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

1. **判定图型**：清点图数量与分面，标注折线/散点/柱状/箱线/热图/等值线/谱图，写入 `figures.json`。
2. **记录坐标轴**：逐轴记 `name/unit/scale/range`，刻度值照图录入，不换算；轴标缺失记 `null`。
3. **逐点读数**：按刻度与网格估读，`read_method` 取 `tick_interp` 或 `digitize`，每点给 `confidence`（0–1）。
4. **记录标注**：误差棒类型（SD/SEM/CI）、显著性标记、样本量写入 `annotations`；未见标注记 `not_shown`。
5. **验收**：核对 CSV 行数与声明点数一致；抽样 5 点回图复核；写 `result.json`。

完成后运行 `python scripts/selfcheck.py --out /app/output`；退出码 2 时按输出补齐。环境无 python 时按第 6 节人工逐项核对。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 点数一致 | = 1.00 | `chart_data.csv` 各 series 行数与 `figures.json` 声明点数相等 |
| 单位完整 | = 1.00 | 每条记录 `unit` 非空，图上无单位时记 `unit_missing` |
| 定位完整 | ≥ 0.95 | 有读数的条目在 `evidence.json` 有定位 |
| 置信分档 | = 1.00 | `confidence < 0.7` 的条目在报告逐条说明原因 |

约束：

- 对数轴按对数刻度读数。
- 图注中的定性描述不得改写为数值。
- 不得为压低不确定性而虚报 `confidence`。

## 7. 状态与边界

`status` 只能取四值：

- `success`：全部产物齐全且过验收
- `partial`：产物可用但存在未过项，`uncertainties` 逐条写明缺什么、差多少
- `cannot_determine`：材料本身不可用（无文字层、无图、乱码、缺 `case.json` 指定字段）
- `rejected`：`output_contract` 无法满足

预算 64 次请求 / 900 秒 / 单响 16384 tokens。每完成一件产物立即写盘。剩余请求少于 8 次时停止扩写，进入验收并写 `result.json`。
