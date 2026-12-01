---
name: paper-struct-parser
description: 把文献拆成可定位、且按阅读顺序排列的块与章节树：双栏栏序还原、页眉页脚剔除、脚注/公式/参考文献分列，表格按单元格展开，每块带 locator 与 order。
---

# 文献文档解析：PDF/DOCX → 可定位块流 + 文档树

## 0. 一句话

把文献拆成可定位、且**按阅读顺序**排列的块与章节树：每块带类型、层级、`locator`（原文位置）与 `order`（阅读顺序）；双栏页按「左栏整列 → 右栏整列」还原，页眉页脚页码分离留档，脚注/公式/参考文献单独成类，表格按单元格展开。

## 1. 什么时候用 / 不用

- **用**：材料是 PDF/DOCX 论文或报告，任务是结构化抽取、建立索引、做后续写作或问答的前处理。
- **不用**：只要一句摘要；材料是纯图片且无 OCR。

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

脚本只用标准库，完成：材料发现 → 多格式抽取（PDF/DOCX/XLSX/PPTX/CSV/JSON/图片元数据）→ **版面还原**（栏序、页眉页脚、表格单元格）→ 分块与 `locator`/`order` 编排 → 事实抽取 → 产物骨架 → `result.json` 回写。跑完先看一眼 stdout 的 `artifacts` 列表。

版面还原由 `scripts/layout.py` 负责，三条降级路径（`layout_mode` 会在报告里如实标注）：

| 条件 | 模式 | 能做什么 |
|---|---|---|
| 有 `pymupdf` | `pymupdf-coords` | 坐标级栏检测（段起点聚类 + 中位数定界）、通栏元素分段、表格单元格切分、页眉页脚按「顶端/底端 + 跨页重复」双判据剔除 |
| 无 `pymupdf` 但有 `-layout` 文本 | `layout-text` | 按行内 ≥3 空格空隙估计栏位，启发式重排（多栏复杂版面需人工复核，已在报告登记） |
| 只有纯文本（标准库抽取） | `text_lines` | 不做栏序猜测，逐行输出并在 `result.json.uncertainties` 声明"无坐标，栏序未启用" |

任一环节报错时按顺序退：`python scripts/run.py ...` → `python /app/work/run.py ...` → 手工按第 3.2 节清单产出（此时 `status` 记 `partial` 并说明引擎未跑通）。


### 3.2 版面层：先定顺序，再切块

顺序错了，切得再细也是错的。三条规则（`layout.py` 已实现，手工核时照此判）：

1. **通栏元素分段**：行内连续、且跨度超过内容区 45% 或跨过栏缝的行（标题、通栏图表、跨栏公式）视为通栏，插在它所在的纵向位置，把页面切成若干段；
2. **段内按栏输出**：一段之内先输出左栏全部（自上而下），再输出右栏全部。绝不按视觉行"左一段右一段"交替拼；
3. **页眉页脚分离**：同时满足"位于页面顶端 8% 或底端 8%"**且**"跨页重复（数字按 # 归一后仍相同）/ 纯页码"才判为页眉页脚，单独留档、不进正文；只在顶端出现过一次的行按普通正文处理，避免误删正文首行。

### 3.3 块的粒度就是质量

最小块 = 一个自然段 或 一个表格行 或 一行正文（PDF 无段落信息时）。判据：

- 段落重组：PDF 断行要拼回段落（行尾无标点 + 下一行首字母小写 → 同一段）；
- 表格：先识别表头，再按行展开；合并单元格在 `text` 里重复填充，不丢列；
- 图注：`图 1 …` / `Fig. 1 …` 单独成块，类型 `figure_caption`，不进正文段落流；
- 标题：靠编号模式（`1`、`1.1`、`第X章`）与样式双重判定，层级取编号点数。

### 3.4 一章一节点，不许平铺

`doc.json` 的 `sections` 必须是树：`section.title` + `paragraphs[]` + `locator`。找不到标题的文档，用“文首未分节”兜底，并在 `parse_report.md` 记一条。

### 3.5 报告要能被反查

`parse_report.md` 必须给出：字符总数、块数、章节数、表格数、图注数，以及**每个文件的抽取器与状态**。评审会拿这些数字与 `blocks.jsonl` 的实际行数对比，对不上就是硬伤。

### 3.6 无文字层的处置

扫描件读到 0 字符时：`status=no_text_layer`，报告里写明“需 OCR，本次未对图像内容作任何推断”，绝不凭图注猜正文。

### 3.7 复核与重跑

```bash
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work   # 重跑，刷新核对指标
python /skills/weekly-skill/scripts/selfcheck.py --out /app/output                              # 验收
```

`selfcheck.py` 退出码 0 才算过；退出码 2 会逐条打印缺什么。它在空目录上必然报缺项——这是它真的在检查的证明。


## 4. 产物规格（逐文件、逐字段）

| 文件 | 内容与字段 |
|---|---|
| `doc.json` | 文档树：文件、章节、段落、表格、图注、元数据 |
| `blocks.jsonl` | 一行一块：id、doc、type、level、text、locator、section |
| `parse_report.md` | 总览、逐文件、块类型分布、章节骨架、缺口、复核路径 |
| `revision_log.md` | 改动与待确认 |
| `material_index.csv` | 材料抽取状态 |
| `equations.csv` | 公式编号对照：`number`、`text`（原文）、`locator`、`order`、`greek`（出现的希腊字母） |
| `references.csv` | 参考文献条目：`index`、`text`、`locator` |
| `result.json` | 契约键 + 状态 + 产物 + checks（含 `two_column_pages`、`running_headers_removed`、`equations`、`references`、`order_is_monotonic`） |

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
| 块可定位 | = 1.00 | `blocks.jsonl` 每行都有 `locator` 且能回到原文 |
| 顺序单调 | = 1.00 | `order` 严格递增（重排后不留空洞、不重复）——`result.json.checks.order_is_monotonic` |
| 结构成树 | ≥ 1 | 识别出的章节数（无标题文档允许为 0，但要在报告说明） |
| 表行完整 | = 1.00 | 材料表格的非空行全部出现在 `blocks.jsonl` 的 `table_row` 块中 |
| 数字自洽 | = 1.00 | 报告中的块数/章节数/公式数/参考数与 json、csv、jsonl 实际统计一致 |
| 栏序可证 | 报告写明 | `parse_report.md` 第二节逐文件给出 `双栏页 / 页眉页脚剔除 / 脚注 / 公式 / 参考`；双栏页数 > 0 时必须能在 `blocks.jsonl` 里看到 `col` 分栏 |
| 公式可对 | 有则全对 | `equations.csv` 每条都有 `number`（无编号写 `unnumbered`）与 `locator`，且 `text` 与原文逐字一致 |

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
4. **`locator` 必须真能回原文。** 格式：`文件名#B段号`（结构化段落）、`文件名#p页/T表号R行`（表格行）、`文件名#p页/L纵坐标`（PDF 行，`L` 后是原始版面纵坐标，单位 pt）。**`locator` 永远写原始位置，重排只改 `order`**——这样"重排"本身可被复核，而不是把原文位置弄丢。编造的 locator 等同编造数据。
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
- 脚本入口：`scripts/run.py`（主流程）、`scripts/layout.py`（版面层：栏序/页眉页脚/表格/公式/参考）、`scripts/selfcheck.py`（验收）、`scripts/core.py` + `scripts/render.py`（底座）。
- 可选依赖：`pymupdf`（有则启用坐标级栏检测与表格切分；无则自动降级，不报错）。表格切分另需 `numpy`，缺省时只做行级输出并在报告登记缺口。
- 参考：[`references/`](references/) 目录，给出判据、模板与反例；示例：[`examples/`](examples/)。
- 维护：判据或产物字段变更时，同步改 `SKILL.md` 第 4/5 节与 `scripts/selfcheck.py` 的核对项，两者必须一致。
