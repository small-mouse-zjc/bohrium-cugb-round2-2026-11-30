# 科研成果转化写作：把结论翻成对象语言，并划清边界

把研究结论转写成面向企业/投资/公众的说明：每条对外说法挂技术依据，标注可量化性，并列出不能说与必须带条件的表述。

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

- `translation_brief.md` — 对象语言版说明：价值句、技术要点、改写规则、常见误用
- `claim_evidence.csv` — `claim_id,claim_lay,technical_basis,evidence_locator,support,quantifiability,allowed_use`
- `boundaries.md` — 不能说的 / 必须带条件的 / 改写对照 / 复核动作
- `revision_log.md` — 改动与待确认
- `result.json` — 契约键 + 状态 + 产物 + checks

## 设计取舍

1. **先落骨架再读材料**：任何情况下 `result.json` 都存在且契约键齐全，避免超时/崩溃导致“零产出”。
2. **脚本只做确定性部分**：抽取、定位、重算、核对、验收；判断与写作交给模型，避免模板腔。
3. **零依赖优先**：只用标准库，外部工具探测到才用；沙箱缺什么都还能出产物。
4. **缺口显式**：材料没有的写成缺口字段，不写套话、不硬编。
