# 学术论文写作：材料 → IMRaD 初稿

把研究材料写成结构完整、逐段可回溯的中文学术论文初稿：段号锚定、数值锚定、图表闭环、缺口显式，产物可直接续写。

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

- `manuscript.md` — 正文，段号 `§S-Pnn`；每段以粗体段号开头
- `source_map.csv` — `para_id,target_section,claim,source_type,source_locator,verbatim`
- `figures_table.csv` — `id,type,caption,data_source,referred_in_para`
- `open_questions.md` — 材料缺口 / 待人工确认 / 抽取告警 / 复核路径
- `revision_log.md` — `项,位置,改动,理由,待人工确认`
- `facts.csv` — `fact_id,value,unit,locator,context`：全部可定位量值
- `material_index.csv` — 每份材料的类型、抽取器、字符数、状态、告警
- `result.json` — `case_id` + 契约键 + `status` + `artifacts` + `uncertainties` + `checks`

## 设计取舍

1. **先落骨架再读材料**：任何情况下 `result.json` 都存在且契约键齐全，避免超时/崩溃导致“零产出”。
2. **脚本只做确定性部分**：抽取、定位、重算、核对、验收；判断与写作交给模型，避免模板腔。
3. **零依赖优先**：只用标准库，外部工具探测到才用；沙箱缺什么都还能出产物。
4. **缺口显式**：材料没有的写成缺口字段，不写套话、不硬编。
