---
name: scholar-pdf-structurer
description: 将学术 PDF 解析为结构化结果：章节树、段落、表格、公式、图表与参考文献，逐块保留页码与区块定位，双栏按原阅读顺序输出。
---

# 文献文档解析

## 1. 用途

将学术 PDF 转为结构完整、可回指页码区块的结构化数据。

不适用于：翻译、摘要、图表数值读数、知识图谱构建。

## 2. 触发

输入为学术 PDF，要求提取结构、表格、公式或转结构化格式。

不触发：仅要求读取单页某段文字。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：页范围、必须保留的结构元素
- PDF 本体

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `doc.json` | `meta/sections[]/blocks[]/tables[]/figures[]/equations[]/refs[]` |
| `blocks.jsonl` | `block_id,type,page,bbox,order,text,ocr` |
| `parse_report.md` | 页数、字符统计、双栏处理、失败页与原因 |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **判版式**：统计每页字符数与文本块横向分布，判定单栏、双栏或混合；双栏按左栏读毕再右栏排序。
2. **切块**：按字号与行距识别标题层级生成 `blocks.jsonl`；页眉、页脚、页码标 `type=header_footer` 并从正文剔除。
3. **抽结构元素**：表格重建 `cells[][]`，公式保留 LaTeX 或原始符号串，图注与图位分开记录。
4. **抽参考文献**：逐条切分，记 `index,raw,parsed`，解析不出字段留空。
5. **验收**：核对正文字符数覆盖率；双栏页抽样复核顺序；写 `parse_report.md`。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 文本覆盖 | ≥ 0.95 | `blocks.jsonl` 正文字符数 / PDF 文本层字符数 |
| 定位完整 | = 1.00 | 每个块有 `page` 与 `bbox` |
| 表格结构 | ≥ 0.90 | 表格 `cells` 行列与图面一致的比例 |
| 失败页显式 | = 1.00 | 无文字层或解析失败页在报告逐页列出 |

约束：

- 页眉页脚不得混入正文。
- 表格不得拍平为单行文本。
- 解析不出内容记 `null` 并列入报告，不猜补。
- 扫描页无文字层时按图像转录，块内 `ocr=true` 并记识别置信度；整页失败逐页列明，不跳过页码。

## 7. 状态与边界

`status` 只能取四值：

- `success`：全部产物齐全且过验收
- `partial`：产物可用但存在未过项，`uncertainties` 逐条写明缺什么、差多少
- `cannot_determine`：材料本身不可用（无文字层、无图、乱码、缺 `case.json` 指定字段）
- `rejected`：`output_contract` 无法满足

硬性边界：

- `/app/output/result.json` 任何情况下都必须存在，含 `case_id`、`output_contract` 全部键、`status`、`artifacts`、`uncertainties`。某项产物缺失时对应键置 `null` 并在 `uncertainties` 写明原因，不得留空文件、不得事后才创建。
- 产物为 `.docx` / `.pptx` / `.drawio` / `.mmd` 等可编辑格式时，须同时输出同名 `.png` 或 `.pdf` 实际渲染预览；无法渲染时写入 `uncertainties` 并将 `status` 降为 `partial`。
- 预算 64 次请求 / 900 秒 / 单响 16384 tokens。每完成一件产物立即写盘。剩余请求少于 8 次时停止扩写，进入验收并写 `result.json`。
