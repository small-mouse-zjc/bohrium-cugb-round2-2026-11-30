---
name: glossary-locked-translator
description: 学术翻译：先锁定术语表，再逐段对齐翻译，跑 QC 核对数字保留率、术语一致率与漏译段，输出纯译文/双语对照/差异清单三种形态。
---

# 学术翻译与双语写作：术语锁死，数字不丢

## 0. 一句话

学术翻译：先锁定术语表，再逐段对齐翻译，跑 QC 核对数字保留率、术语一致率与漏译段，输出纯译文/双语对照/差异清单三种形态。

## 1. 什么时候用 / 不用

- **用**：任务要求把摘要/方法/结果段译成另一种语言，或要双语对照、术语统一、回译检查。
- **不用**：要求改写润色而非翻译；要求翻译创意文本。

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


### 3.2 两段式执行（不要一步到底）

```bash
# 第一段：切句、抽术语、写 translation.md 骨架
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work --stage init
# 第二段：你逐段填完译文后，跑 QC
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work --stage qc
```

### 3.3 逐段翻译（这是你要亲手做的部分）

`translation.md` 的骨架里每段长这样：`**S02** （待译）原文：...`。你的动作是**把“（待译）原文：…”整段替换成译文**，保留 `**Sxx**` 编号。规矩：

1. 编号不许增、不许删、不许改序——编号就是对齐锚点；
2. 术语一律用 `glossary.csv` 的 `term_tgt`；表里是空的，你第一次定名后要回填该列，后面全程一致；
3. 数字、单位、样本量、`p` 值、引用标记原样搬过去，不换算、不四舍五入；
4. 一句对一句，不合并、不拆分（合并会让 QC 报长度比异常）。

### 3.4 三种交付形态的选择

`task.md` 要求哪种就交哪种，`output_contract` 说了算：

| 形态 | 形态判据 | 落到哪个文件 |
|---|---|---|
| 纯译文 | 只要求译文 | `translation.md` 为主体，`bilingual.*` 仍要出（作核对用） |
| 双语对照 | 要求原文与译文并列 | `bilingual.md` 为主体 |
| 带修订标记 | 要求留改动痕迹 | `diff.md` 逐条列出改前/改后/理由 |

### 3.5 QC 读数怎么看

`qc.json` 的 `status=pass` 需要：完成度 ≥0.98、数字保留率 ≥0.99、无中文残留（译入英文时）。不达标就看 `diff.md` 第二节逐条差异，改完重跑 `--stage qc`。

### 3.4 复核与重跑

```bash
python /skills/weekly-skill/scripts/run.py --input /input --out /app/output --work /app/work   # 重跑，刷新核对指标
python /skills/weekly-skill/scripts/selfcheck.py --out /app/output                              # 验收
```

`selfcheck.py` 退出码 0 才算过；退出码 2 会逐条打印缺什么。它在空目录上必然报缺项——这是它真的在检查的证明。


## 4. 产物规格（逐文件、逐字段）

| 文件 | 内容与字段 |
|---|---|
| `glossary.csv` | `term_src,term_tgt,evidence_locator,status,constraint` |
| `translation.md` | 纯译文，每段 `**Sxx** 译文` |
| `bilingual.json` | 逐段对齐：原文、译文、locator、数字是否保留、长度比 |
| `bilingual.md` | 双语对照表 |
| `diff.md` | 量化指标 + 逐条差异 + 术语执行情况 |
| `qc.json` | 完成度、数字保留率、术语一致率、漏译清单、判定 |
| `revision_log.md` | 改动与待确认 |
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
| 完成度 | ≥ 0.98 | 有译文的 Sxx 段数 / 总段数 |
| 数字保留 | ≥ 0.99 | 译文中数字集合（含英文数词归一）与原文一致的比例 |
| 术语一致 | ≥ 0.95 | 材料给定术语在译文中按 `term_tgt` 出现的比例 |
| 无残留 | = 0 | 译入英文时译文段内的中文残留条数；译入中文时英文残留条数 |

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
