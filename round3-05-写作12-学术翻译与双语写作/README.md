# 学术翻译与双语写作：术语锁死，数字不丢

学术翻译：先锁定术语表，再逐段对齐翻译，跑 QC 核对数字保留率、术语一致率与漏译段，输出纯译文/双语对照/差异清单三种形态。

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

- `glossary.csv` — `term_src,term_tgt,evidence_locator,status,constraint`
- `translation.md` — 纯译文，每段 `**Sxx** 译文`
- `bilingual.json` — 逐段对齐：原文、译文、locator、数字是否保留、长度比
- `bilingual.md` — 双语对照表
- `diff.md` — 量化指标 + 逐条差异 + 术语执行情况
- `qc.json` — 完成度、数字保留率、术语一致率、漏译清单、判定
- `revision_log.md` — 改动与待确认
- `result.json` — 契约键 + 状态 + 产物 + checks

## 设计取舍

1. **先落骨架再读材料**：任何情况下 `result.json` 都存在且契约键齐全，避免超时/崩溃导致“零产出”。
2. **脚本只做确定性部分**：抽取、定位、重算、核对、验收；判断与写作交给模型，避免模板腔。
3. **零依赖优先**：只用标准库，外部工具探测到才用；沙箱缺什么都还能出产物。
4. **缺口显式**：材料没有的写成缺口字段，不写套话、不硬编。
