# 结果与讨论章节写作：数要对得上，话要撑得住

写结果与讨论：结果段只用表内可重算的量，讨论段区分可直接读出/合理推断/无法确定，并用脚本把正文百分比与表内重算值逐条对账。

## 目录结构

```
SKILL.md                      唯一执行入口（平台按此加载）
environment/resources.yaml    资源声明
scripts/run.py                主流程：读材料 → 抽事实 → 出产物 → 写 result.json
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

- `results.md` — 结果章，一句一个量，带 locator
- `discussion.md` — 讨论章，分“可以说的/不能说的/与文献的关系”
- `numbers_check.csv` — `check_id,item,stated_value,computed_value,formula,source_locator,verdict,note`
- `claim_ledger.md` — 论断台账：论断、类型、依据、处置
- `revision_log.md` — 改动与待确认
- `facts.csv` — 可定位量值
- `result.json` — 契约键 + 状态 + 产物 + checks

## 设计取舍

1. **先落骨架再读材料**：任何情况下 `result.json` 都存在且契约键齐全，避免超时/崩溃导致“零产出”。
2. **脚本只做确定性部分**：抽取、定位、重算、核对、验收；判断与写作交给模型，避免模板腔。
3. **零依赖优先**：只用标准库，外部工具探测到才用；沙箱缺什么都还能出产物。
4. **缺口显式**：材料没有的写成缺口字段，不写套话、不硬编。
