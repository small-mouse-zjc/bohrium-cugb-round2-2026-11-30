---
name: figure-table-reader
description: 读科研图表：登记每张原图与每张原表，把表格逐格结构化为可复算数据，把图面数值分成可直接读出/可推断/无法确定三档，绝不臆造数据点。
---

# 科研图表解析：原图 + 原表 → 结构化数据

## 0. 一句话

读科研图表：登记每张原图与每张原表，把表格逐格结构化为可复算数据，把图面数值分成可直接读出/可推断/无法确定三档，绝不臆造数据点。

## 1. 什么时候用 / 不用

- **用**：材料里有图（位图/矢量图）或表，任务要求读出数值、趋势、轴与单位、显著性标记。
- **不用**：纯文字问答；要求从零画图；要求补全材料里没有的实验数据。

## 2. 运行契约

| 项 | 约定 |
|---|---|
| 输入 | `/input/case.json`（`case_id` + `output_contract`）、`/input/task.md`、`/input/` 下的材料本体 |
| 工作区 | `/app/work`（中间件、抽取结果） |
| 交付区 | `/app/output`（最终产物 + `result.json`） |
| 安装位置 | 本包被安装在 `/skills/weekly-skill`，`SKILL.md` 是唯一入口 |
| 预算 | 64 次模型请求 / 900 秒 / 单响 16384 tokens |
| 资源 | ≤50 个 UTF-8 文本文件，单文件 ≤500KB，合计 ≤2MB，无软链 |

`output_contract` 与本文件冲突时，一律以 `output_contract` 为准；契约里出现了本文件未列的键，就按同样的“一个键 = 一个同名产物”的规则补出来。

## 3. 执行顺序（照做，不要跳步）

### 3.0 先落骨架（必须第一步，30 秒内完成）

在**读任何材料之前**，先写 `/app/output/result.json`：

```json
{
  "case_id": "<从 case.json 复制；没有就写 unknown>",
  "status": "partial",
  "artifacts": [],
  "uncertainties": ["骨架已落盘，产物生成中"],
  "<output_contract 的每个键>": null
}
```

此后每完成一件产物，立刻回来把该键改成产物文件名、把文件加进 `artifacts`。这一步的作用是：即使后面超时、崩溃、被截断，`result.json` 依然存在且契约键齐全，不会因为“没有产出”被判 0。


### 3.1 跑引擎（把确定性活先干完）

```bash
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work
```

脚本只用标准库，完成：材料发现 → 多格式抽取（PDF/DOCX/XLSX/PPTX/CSV/JSON/图片元数据）→ 分块与 `locator` 编排 → 事实抽取 → 产物骨架 → `result.json` 回写。跑完先看一眼 stdout 的 `artifacts` 列表。

任一环节报错时按顺序退：`python scripts/run.py ...` → `python /app/work/run.py ...` → 手工按第 3.2 节清单产出（此时 `status` 记 `partial` 并说明引擎未跑通）。


### 3.2 先做“必做对象清点”（最容易漏的一步）

`reading_report.md` 第一节必须是两张清单：**原图清单**（每例至少 1 张原图，写文件名、像素尺寸、图注）与**原表清单**（每张表的规模与表头）。材料给了几张就登记几张，一张都不许少；材料没给原图只有图注的，登记 `caption_only` 并写明“仅能引用图注文字”。

### 3.3 三档判定：这是本题的核心工艺

对每一个数值，先判它属于哪一档，再决定怎么写：

| 档 | 判据 | 写法 |
|---|---|---|
| 可直接读出 | 表格单元格、正文带单位原句、OCR 出的坐标轴刻度 | `值 + 单位 + locator`，`method=direct_table_cell/text_extract` |
| 可推断 | 由已读数值算出来（变化率、差值、比值） | 必须写公式与两个输入值：`(after-before)/|before|*100`，`method=computed` |
| 无法确定 | 只有位图、没刻度、没标定；图例缺失；轴被裁 | 写进“无法确定”节，`certainty=not_provided`，**一个点都不许造** |

补充规则：

- 坐标轴类型（线性/对数/双轴）能从图中读出就写，读不出写“未提供刻度信息”，不许默认线性；
- 单位量级：`mV` 与 `V`、`µm` 与 `nm` 不许互换；表头 `/mD`、`(%)` 里的单位要抄进 `unit` 列；
- 误差线：图上有误差线但没给数值 → 记 `error_bar: present, values: not_provided`；
- 显著性标记（`*`、`**`、`p<0.05`）：只转写标记本身，不反推 p 值；
- 多子图：`figure_id` 要带子图号（`FIG-2a`），不许把 a 图的值挂到 b 图。

### 3.4 把“表”变成“序列”时保持可复算

`chart_data.csv` 只做**列到序列的映射**，不做插值、不做平滑、不补缺失点。缺的点留空行并在 `evidence.json` 记 `missing`。

### 3.4 复核与重跑

```bash
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work   # 重跑，刷新核对指标
python /skills/weekly-skill/scripts/selfcheck.py --out /app/output                              # 验收
```

`selfcheck.py` 退出码 0 才算过；退出码 2 会逐条打印缺什么。它在空目录上必然报缺项——这是它真的在检查的证明。


## 4. 产物规格（逐文件、逐字段）

| 文件 | 内容与字段 |
|---|---|
| `figures.json` | 每张图：文件、像素尺寸、图注、可读性、轴与标定说明 |
| `chart_data.csv` | `chart_id,series,x_field,x,y,unit,locator`：由表列转出的序列 |
| `table_data.csv` | `table_id,row,col,header,unit,value,locator`：逐格 |
| `evidence.json` | 每条数值/结论一条：值、单位、locator、读取方式、确定性 |
| `reading_report.md` | 必做对象清点 + 可直接读出 + 可推断 + 无法确定 + 复核路径 |
| `revision_log.md` | 改了什么、为什么、哪些待人工确认 |
| `material_index.csv` | 材料抽取状态 |
| `result.json` | 契约键 + 状态 + 产物 + 不确定性 + checks |

所有产物写进 `/app/output`，文件名与 `output_contract` 保持一致；契约要求但本表未列的文件，按同名同义补出。

## 5. 验收（全部可计算，不许写“质量良好”）

| 指标 | 门槛 | 算法 |
|---|---|---|
| 契约覆盖 | = 1.00 | `output_contract` 的每个键在 `result.json` 中非 null，且同名字节数 > 0 |
| 产物一致 | = 1.00 | `result.json.artifacts` 的路径集合 = `/app/output` 下实际文件集合（除 `result.json`） |
| 可回溯 | ≥ 0.95 | 事实性条目中带 `locator` 的比例；`locator` 必须能在材料里定位到 |
| 无占位 | = 0 | 全产物不含 `TODO`、`待补`、`xxx`、`（待译）` 等占位符 |
| 无越界 | = 0 | 产物中不出现材料与 `task.md` 之外的数值/文献/人名 |
| 自检 | 退出码 0 | `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output` |

任一项不过：先修；修不动就在 `result.json.uncertainties` 写明缺什么、差多少，并把 `status` 降为 `partial`。绝不用“看起来对”的产物冒充通过。

本题专属门槛：

| 指标 | 门槛 | 算法 |
|---|---|---|
| 对象覆盖 | = 1.00 | 材料中每张图、每张表在 `figures.json`/`table_data.csv` 中都有登记 |
| 逐格完整 | = 1.00 | 表内非空单元格全部进入 `table_data.csv` |
| 无越界数值 | = 0 | `chart_data.csv` 中不存在表中没有的点 |
| 路径可查 | = 1.00 | 每条 evidence 都有 `method` 与 `locator` |

## 6. 状态四值（只准用这四个）

| status | 判定条件 |
|---|---|
| `success` | 契约键全覆盖、验收全过、`uncertainties` 为空 |
| `partial` | 产物可用但存在未过项；每条未过项在 `uncertainties` 里写清“缺什么 / 差多少 / 补什么能过” |
| `cannot_determine` | 材料本身不可用：无文字层、无图无表、编码乱码、`case.json` 缺关键字段。此时仍要写出 `result.json` 与已能完成的登记表 |
| `rejected` | `output_contract` 要求的内容与材料性质根本冲突（如要求从纯文本里提取像素数据）。写明冲突点，不硬编 |

`result.json` 在任何情况下都必须存在，且包含：`case_id`、`output_contract` 全部键、`status`、`artifacts`、`uncertainties`。缺产物时该键置 `null` 并在 `uncertainties` 说明原因——不许事后才创建，不许留空文件。


## 7. 硬边界

1. **数字只能来自材料。** 材料没有的量值、样本量、误差、p 值、DOI、作者、年份，一个字都不许写；缺了就进 `uncertainties` 或 `not_provided`。
2. **单位与精度照抄。** 不把 `mV` 写成 `V`，不把 `2.3 个百分点` 写成 `2.3%`，不二次舍入。
3. **可编辑产物必须有真预览。** `.docx/.pptx/.xmmd/.svg` 另存同名 `.png` 或 `.pdf`；渲染不了就降级 `status` 并在 `uncertainties` 说明，不许用空白图充数。
4. **`locator` 必须真能回原文。** 格式：`文件名#B段号`（段落）、`文件名#T表号R行C列`（表格单元格）、`文件名#p页/L行`（PDF 行）。编造的 locator 等同编造数据。
5. **不许交预制答案。** 本包里没有、也不许塞入任何“标准答案”或测试集；所有产物必须由本次材料推出。


## 8. 故障处置

| 现象 | 处置 |
|---|---|
| `python` 找不到脚本（`/skills/weekly-skill` 不存在） | 改用 `python scripts/run.py`（在包目录内），再不行用 `/app/work` 下已复制的脚本；三条都失败则按第 3.2 节清单手工产出 |
| `case.json` 不存在或为空 | 用 `{}` 兜底：`case_id` 记 `unknown`，按 `/input/task.md` 与目录内全部材料执行，`status` 记 `partial` |
| 材料是扫描 PDF（无文字层） | 只用能读出的部分；读不出的登记为缺口。OCR 不可用时不许猜内容 |
| 表格跨页断裂 / 合并单元格 | 按行展开时保留原始行列号；断行处标 `continuation`，不拼成新行 |
| 产物写不进 `/app/output` | 写 `/app/work/out` 并在 `result.json` 里把路径写全，`status=partial` 并说明 |
| 剩余请求 < 8 次 | 停止扩写，转入验收：补齐 `result.json`、跑 selfcheck、把未完成项写进 `uncertainties` |


## 9. 资源与版本

- 运行环境：Python 3.10+，仅标准库；可选外部工具（`pdftotext` / `tesseract` / 任何渲染器）探测到即用，探测不到自动降级。
- 脚本入口：`scripts/run.py`（主流程）、`scripts/selfcheck.py`（验收）、`scripts/core.py` + `scripts/render.py`（底座）。
- 参考：[`references/`](references/) 目录，给出判据、模板与反例；示例：[`examples/`](examples/)。
- 维护：判据或产物字段变更时，同步改 `SKILL.md` 第 4/5 节与 `scripts/selfcheck.py` 的核对项，两者必须一致。
