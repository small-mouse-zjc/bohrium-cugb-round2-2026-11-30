# 科研图表解析：原图 + 原表 → 结构化数据

读科研图表：登记每张原图与每张原表，把表格逐格结构化为可复算数据，把图面数值分成可直接读出/可推断/无法确定三档，绝不臆造数据点。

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

- `figures.json` — 每张图：文件、像素尺寸、图注、可读性、轴与标定说明
- `chart_data.csv` — `chart_id,series,x_field,x,y,unit,locator`：由表列转出的序列
- `table_data.csv` — `table_id,row,col,header,unit,value,locator`：逐格
- `evidence.json` — 每条数值/结论一条：值、单位、locator、读取方式、确定性
- `reading_report.md` — 必做对象清点 + 可直接读出 + 可推断 + 无法确定 + 复核路径
- `revision_log.md` — 改了什么、为什么、哪些待人工确认
- `material_index.csv` — 材料抽取状态
- `result.json` — 契约键 + 状态 + 产物 + 不确定性 + checks

## 设计取舍

1. **先落骨架再读材料**：任何情况下 `result.json` 都存在且契约键齐全，避免超时/崩溃导致“零产出”。
2. **脚本只做确定性部分**：抽取、定位、重算、核对、验收；判断与写作交给模型，避免模板腔。
3. **零依赖优先**：只用标准库，外部工具探测到才用；沙箱缺什么都还能出产物。
4. **缺口显式**：材料没有的写成缺口字段，不写套话、不硬编。
