---
name: evidence-mindmap-builder
description: 把材料整理成可编辑导图：一级分支按语义归并，每个叶子节点挂原文定位，输出 mmd/json/svg/png 四种形态供不同工具继续编辑。
---

# 思维导图：材料 → 可编辑导图 + 节点证据

## 0. 一句话

把材料整理成可编辑导图：一级分支按语义归并，每个叶子节点挂原文定位，输出 mmd/json/svg/png 四种形态供不同工具继续编辑。

## 1. 什么时候用 / 不用

- **用**：任务要求做思维导图、结构梳理、汇报提纲图、概念关系图。
- **不用**：要求做图表（数据图）；要求写长文；材料为空。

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


### 3.2 层级规则（决定导图好不好看）

- **根节点**：材料标题（不是任务标题）；
- **一级分支**：固定五支——`研究问题 / 材料与方法 / 结果与证据 / 局限与缺口 / 结论与下一步`。材料缺哪支就不出哪支，不许硬凑；
- **叶子节点**：一句一条，≤40 字，必须是原文可定位的陈述句，不是关键词标签；
- **同级粒度**：同一分支下每条长度接近，不许一条 5 字、一条 50 字。

### 3.3 关系与证据

- 只表达材料里有依据的关系。材料没写因果，就不要在 mmd 里造箭头；
- `node_evidence.csv` 每个叶子一行，`locator` 指回原文；分支行写 `node_type=branch`、`locator=—`（分支是归类，不是事实）；
- 材料里明确写了“未做/未报告”的句子，归到“局限与缺口”，不要归到结果。

### 3.4 四种形态各管一件事

| 文件 | 用途 | 注意 |
|---|---|---|
| `mindmap.mmd` | 继续编辑（mermaid 语法） | 节点文字里的 `[](){}` 要清掉，否则渲染失败 |
| `mindmap.json` | 程序读取 | 必须含 evidence，便于机器核验 |
| `mindmap.svg` | 看图（文字最全） | 无依赖生成，一定存在 |
| `mindmap.png` | 快速预览 | 必须有真实内容；无 CJK 字体时是骨架图，要在 `uncertainties` 写明 |

### 3.5 规模控制

节点总数超过 40 个时，把二级节点合并同类项（同一对象的多个指标合成一条），否则图不可读。

### 3.4 复核与重跑

```bash
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work   # 重跑，刷新核对指标
python /skills/weekly-skill/scripts/selfcheck.py --out /app/output                              # 验收
```

`selfcheck.py` 退出码 0 才算过；退出码 2 会逐条打印缺什么。它在空目录上必然报缺项——这是它真的在检查的证明。


## 4. 产物规格（逐文件、逐字段）

| 文件 | 内容与字段 |
|---|---|
| `mindmap.mmd` | Mermaid mindmap 源码，可直接粘进任何支持 mmd 的编辑器 |
| `mindmap.json` | 树结构：id、label、children、evidence |
| `mindmap.png` | 渲染预览（真实位图，非占位） |
| `mindmap.svg` | 矢量版，文字最全，浏览器可直接打开 |
| `node_evidence.csv` | `node_id,label,node_type,locator,source_file,block_kind` |
| `revision_log.md` | 改动与待确认 |
| `material_index.csv` | 材料抽取状态 |
| `result.json` | 契约键 + 状态 + 产物 + checks |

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
| 节点有据 | = 1.00 | 叶子节点中 `locator` 非空的比例 |
| 分支齐全 | ≥ 3 | 五个固定分支中实际出现且非空的分支数 |
| 图可打开 | = 1 | `mindmap.png` 为非零字节真实位图，`mindmap.mmd` 首行为 `mindmap` |
| 规模可控 | ≤ 40 | 节点总数 |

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
