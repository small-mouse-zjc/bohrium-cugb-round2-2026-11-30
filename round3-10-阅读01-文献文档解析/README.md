# 文献文档解析：PDF/DOCX → 可定位块流 + 文档树

把文献拆成可定位、且按阅读顺序排列的块与章节树：双栏栏序还原、页眉页脚剔除、脚注/公式/参考文献分列，表格按单元格展开。

## 目录结构

```
SKILL.md                      唯一执行入口（平台按此加载）
environment/resources.yaml    资源声明
scripts/run.py                主流程：读材料 → 版面还原 → 出产物 → 写 result.json
scripts/layout.py             版面层：栏序还原、页眉页脚剔除、表格单元格、脚注/公式/参考文献
scripts/selfcheck.py          验收：契约/产物/回溯/占位/越界
scripts/core.py               底座：材料发现、多格式抽取、分块定位、事实抽取
scripts/render.py             渲染：SVG 零依赖 + PNG（PIL/matplotlib/标准库降级）
references/                   判据、模板、反例
examples/                     最小调用示例（明确标注为示例，非正式结果）
GITHUB_URL.txt                公开作品链接
```

## 快速开始

```bash
python scripts/run.py --input /input --out /app/output --work /app/work
python scripts/selfcheck.py --out /app/output
```

## 产物

- `doc.json` — 文档树：文件、章节、段落、表格、图注、脚注、公式、参考文献、版面统计
- `blocks.jsonl` — 一行一块：id、order（阅读顺序）、doc、type、level、text、locator（原文位置）、col、section
- `parse_report.md` — 总览、逐文件、块类型分布、章节骨架、缺口、复核路径
- `revision_log.md` — 改动与待确认
- `material_index.csv` — 材料抽取状态
- `equations.csv` — 公式编号对照（number / text / locator / order / greek）
- `references.csv` — 参考文献条目（index / text / locator）
- `result.json` — 契约键 + 状态 + 产物 + checks

## 设计取舍

1. **先落骨架再读材料**：任何情况下 `result.json` 都存在且契约键齐全，避免超时/崩溃导致“零产出”。
2. **脚本只做确定性部分**：抽取、定位、重算、核对、验收；判断与写作交给模型，避免模板腔。
3. **零依赖优先**：只用标准库，外部工具（pymupdf / pdftotext / 渲染器）探测到才用；沙箱缺什么都还能出产物，且降级路径在报告里如实标注。
4. **重排不改定位**：`locator` 记原始页与原始纵坐标，`order` 记阅读顺序——栏序修正可被反查，而不是把原文位置弄丢。
5. **缺口显式**：材料没有的写成缺口字段，不写套话、不硬编。
