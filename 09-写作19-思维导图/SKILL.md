---
name: evidence-mindmap-builder
description: 将科研材料组织为可编辑思维导图：先定根与层级，再逐节点挂证据定位，输出 Mermaid 源、结构化 JSON、真实渲染预览与节点证据表。
---

# 思维导图

## 1. 用途

产出可打开、可编辑、逐节点有证据的思维导图。

不适用于：文字提纲、流程图、海报设计、论文写作。

## 2. 触发

要求将论文、项目或会议材料整理为思维导图或知识结构图。

不触发：仅要求列提纲或绘制流程箭头图。

## 3. 输入

- `/input/case.json`：`case_id`、`output_contract`
- `/input/task.md`：用途、层级深度、节点规模
- 材料本体

`output_contract` 与本文件冲突时，以 `output_contract` 为准。

## 4. 输出（写入 `/app/output/`）

| 文件 | 字段 |
|---|---|
| `mindmap.mmd` | Mermaid mindmap 源 |
| `mindmap.json` | `id,parent,label,level,evidence_locator,node_type` |
| `mindmap.png` | 实际渲染的预览图；不可渲染时同时给 `mindmap.svg` |
| `node_evidence.csv` | `node_id,label,source_locator,quote` |
| `revision_log.md` | `item,target_section,change,reason,human_confirm`：逐条改动与待人工确认项 |
| `result.json` | `case_id` + `output_contract` 全字段 + `status` + `artifacts` + `uncertainties` |

## 5. 步骤

0. **先落骨架**：读材料前先写 `/app/output/result.json`（`case_id`、`output_contract` 全部键置 `null`、`status: "partial"`、`artifacts: []`、`uncertainties: []`），此后每完成一件产物即更新 `artifacts` 与对应键。

1. **定根与一级**：根节点为研究对象加任务；一级节点 3–6 个，覆盖材料主体。
2. **建层级**：每节点下 2–5 个子节点，同级粒度一致，避免交叉分类。
3. **挂证据**：非根节点写 `evidence_locator` 与逐字 `quote`（≤60 字）。
4. **渲染预览**：渲染 `mindmap.png`；渲染失败改用 SVG 并在 `uncertainties` 说明。
5. **验收**：核对节点数、最大深度、证据覆盖率，确认预览与 JSON 标签一致。

完成后运行 `python /skills/weekly-skill/scripts/selfcheck.py --out /app/output`；该路径不存在时改用 `python scripts/selfcheck.py --out /app/output`；两者均不可用时按第 6 节人工逐项核对。退出码 2 时按输出补齐。

## 6. 验收

| 指标 | 门槛 | 算法 |
|---|---|---|
| 节点证据覆盖 | ≥ 0.95 | 非根节点 `evidence_locator` 非空比例 |
| 层级合理 | = 1.00 | 最大深度 ≤4，同级节点 2–5 个 |
| 预览有效 | = 1.00 | `mindmap.png` 可解码、尺寸大于 0、标签与 JSON 一致 |
| 根唯一 | = 1.00 | `parent=null` 的节点恰为 1 个 |

约束：

- 不交占位图，须为实际渲染结果。
- 节点标签为归并后的短语，不直接用长句原文。
- 装饰性词汇不作节点。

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
