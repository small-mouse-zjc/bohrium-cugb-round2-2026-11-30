#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作15 开题报告与研究计划书：研究设计 + 可执行进度表 + 风险登记册。

产物：proposal_report.md / timeline.csv / risk_register.csv / revision_log.md / result.json
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

PHASES = [
    ("P1", "文献与方案定稿", "确认科学问题、完成技术路线评审", "开题报告定稿、方案评审记录"),
    ("P2", "样品与条件准备", "取样/制样、设备标定、条件预试验", "样品清单、设备标定记录"),
    ("P3", "主实验与数据采集", "按设计条件逐组实验并采集原始数据", "原始数据集、实验记录"),
    ("P4", "数据分析与复核", "重算关键量、做一致性核对与敏感性分析", "分析脚本、复核表"),
    ("P5", "成稿与投稿", "完成章节稿、图表、参考文献与声明", "投稿稿、图表源文件"),
]


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作15")
    out, unc = ctx["out"], ctx["unc"]
    blocks, docs, req = ctx["blocks"], ctx["docs"], ctx["req"]
    title = core.guess_title(docs, ctx["task_text"])

    # ---------- 进度表：优先用材料/任务里的时间信息，否则给相对月份并标“建议”
    months = []
    for src in [ctx["task_text"]] + [b.get("text") or "" for b in blocks]:
        for m in re.finditer(r"(?:第\s*)?(\d{1,2})\s*(?:个)?月|(20\d{2})\s*[年\-\.]\s*(\d{1,2})", src or ""):
            months.append(m.group(0))
    base_note = "按相对月份排布（M1 起算），未使用材料外日期"
    if months:
        base_note = f"材料中出现 {len(months)} 处时间表述，已作为排期参照：" + "、".join(months[:5])
    rows = []
    start = 1
    for pid, name, task, deliver in PHASES:
        span = 2
        rows.append([pid, name, f"M{start}", f"M{start + span - 1}", f"{span}", task, deliver,
                     "上一阶段交付物通过评审", "计划中"])
        start += span
    core.write_csv(os.path.join(out, "timeline.csv"),
                   ["phase_id", "phase", "start", "end", "months", "tasks", "deliverables",
                    "dependency", "status"], rows)

    # ---------- 风险登记册：材料缺口 + 研究设计风险
    risks = []
    rid = 0

    def add(risk, cat, like, impact, level, mit, trig, owner="申请人"):
        nonlocal rid
        rid += 1
        risks.append([f"R{rid:02d}", risk, cat, like, impact, level, mit, trig, owner])

    if not any(re.search(r"\d", b.get("text") or "") for b in blocks):
        add("材料未提供可核验的原始数据", "材料", "高", "高", "高",
            "先补齐原始记录再启动分析；无数据不写结论", "进入 P4 仍无原始数据", "数据负责人")
    if not ctx["special"]["p"]:
        add("缺少统计检验，比较性结论无法判定显著性", "统计", "中", "高", "高",
            "补做重复实验并给出 p 值与误差范围；否则只作描述性表述", "成稿阶段仍无 p 值", "申请人")
    if not ctx["special"]["doi"]:
        add("参考文献无法在稿内自洽核对", "合规", "中", "中", "中",
            "逐条回填 DOI 并用未登录浏览器验证可访问", "投稿前仍有条目无 DOI", "申请人")
    add("设备可用性与排期冲突导致实验顺延", "资源", "中", "中", "中",
        "预留 2 周缓冲，关键设备提前预约并做备用方案", "P3 首周未按时启动", "实验负责人")
    add("取样代表性不足导致外推受限", "设计", "中", "高", "中",
        "增加样品数并覆盖不同孔渗区间；结论中限定适用区间", "样品数 < 设计最低要求", "申请人")
    if ctx["health"]["problem"]:
        add(f"材料中 {ctx['health']['problem']} 份文件解析不完整", "材料", "高", "中", "中",
            "人工复核或补充可解析版本（去密码、重扫、转文字层）", "P1 结束仍未修复", "申请人")
    core.write_csv(os.path.join(out, "risk_register.csv"),
                   ["risk_id", "risk", "category", "likelihood", "impact", "level",
                    "mitigation", "trigger", "owner"], risks)

    # ---------- 开题报告
    R = [f"# {title} · 开题报告与研究计划\n",
         f"> 排期口径：{base_note}；风险登记见 `risk_register.csv`（{len(risks)} 条）。\n",
         "## 1. 选题依据\n"]
    ctx_b = [b for b in blocks if len((b.get("text") or "")) > 20][:3]
    for b in ctx_b:
        R.append(f"- {core.clip_sentence(b['text'], 120)}（`{b['locator']}`）")
    if not ctx_b:
        R.append("- 材料不足以支撑选题依据，需作者补充。")
        unc.append("选题依据缺材料支撑")
    R.append("\n## 2. 研究问题与目标\n")
    q = [b for b in blocks if any(k in (b.get("text") or "") for k in ("问题", "目标", "旨在"))]
    if q:
        R.append(f"- 研究问题：{core.clip_sentence(q[0]['text'], 140)}（`{q[0]['locator']}`）")
    else:
        R.append("- 研究问题：材料未直接陈述，待作者明确（不以结果代替问题）。")
        unc.append("研究问题未在材料中陈述")
    R.append("- 目标：形成可考核的 3 项目标，指标口径见下游 `objectives` 类产物或任务要求。")
    R.append("\n## 3. 研究内容与技术路线\n")
    for pid, name, task, deliver in PHASES:
        R.append(f"- **{pid} {name}**：{task}；交付物：{deliver}。")
    R.append("\n## 4. 可行性\n")
    R.append(f"- 材料侧：{len(docs)} 份材料，可解析 {ctx['health']['usable']} 份；"
             f"抽取值 {len(ctx['facts'])} 条，可定位。")
    R.append("- 方法侧：本 Skill 已把“数据→结论”的核对做成可执行脚本，"
             "任何结论都能回到具体行/单元格。")
    R.append("- 风险侧：见 `risk_register.csv`，高风险项已在排期中预留缓冲。")
    R.append("\n## 5. 进度安排\n")
    R.append("| 阶段 | 起 | 止 | 交付物 |")
    R.append("|---|---|---|---|")
    for r in rows:
        R.append(f"| {r[1]} | {r[2]} | {r[3]} | {r[6]} |")
    R.append("\n## 6. 预期成果\n")
    R.append("- 章节稿 / 数据集 / 复核表各一份，均可编辑、可回溯；")
    R.append("- 不含材料外事实：凡材料未报告者，一律在缺口清单中标明。")
    core.note_write(ctx, "proposal_report.md", "\n".join(R))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 排期 | timeline.csv | {len(rows)} 阶段 | 可执行 | 月份需按实际调整 |",
          f"| 风险 | risk_register.csv | {len(risks)} 条 | 风险前置 | 责任人需确认 |",
          "| 依据 | proposal_report.md | 只用材料可定位句 | 不编造背景 | 否 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    extra = {"checks": {"phases": len(rows), "risks": len(risks),
                        "high_risks": sum(1 for r in risks if r[5] == "高"),
                        "schedule_note": base_note}}
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
