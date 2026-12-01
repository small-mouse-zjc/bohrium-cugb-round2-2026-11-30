#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作14 基金申请书写作：七要素骨架 + 要素—段落—证据三级对应 + 目标可考核化。

产物：proposal.md / elements_map.csv / objectives.csv / innovation_check.md
      / revision_log.md / facts.csv / result.json
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

ELEMENTS = [
    ("E1", "需求与意义", ("需求", "意义", "背景", "重要", "应用", "价值", "迫切", "盆地", "储层")),
    ("E2", "科学问题", ("问题", "机理", "机制", "未知", "尚不", "question", "unknown")),
    ("E3", "研究目标", ("目标", "旨在", "拟解决", "objective", "aim")),
    ("E4", "研究内容", ("研究内容", "内容包括", "任务包括", "拟开展", "将开展", "content", "workpackage")),
    ("E5", "研究方案与技术路线", ("方案", "路线", "方法", "步骤", "流程", "设计", "实验设置", "测定",
                                 "注入", "method", "route", "protocol")),
    ("E6", "创新点", ("创新", "首次", "不同", "区别", "novel", "innovation")),
    ("E7", "预期成果与考核指标", ("预期", "成果", "指标", "发表", "专利", "交付", "deliverable")),
]


NEG = ("未开展", "未进行", "无法", "尚未", "缺乏", "不具备", "not performed")


def find_for_element(blocks, keys):
    """命中即收，但排除否定语境（“未开展…”不能当研究内容）。按信息量排序。"""
    hits = []
    for b in blocks:
        t = (b.get("text") or "").strip()
        if len(t) < 10 or t.startswith("#"):
            continue
        if not any(k.lower() in t.lower() for k in keys):
            continue
        if any(n in t for n in NEG):
            continue
        score = len(t) + (10 if re.search(r"\d", t) else 0)
        hits.append((score, b))
    hits.sort(key=lambda x: -x[0])
    return [b for _s, b in hits]


GAP_TEXT = {
    "E1": "需求与意义：材料未提供政策/产业需求或应用价值表述；本节需作者补充立项背景，不代拟。",
    "E2": "科学问题：材料未明确提出待解决的科学问题；需作者从结果反推问题边界后补写。",
    "E3": "研究目标：材料未给出目标陈述；目标须可考核，待作者确定后回填指标。",
    "E4": "研究内容：材料未给出研究内容的分解；不得以实验结果代替内容设计。",
    "E5": "研究方案与技术路线：材料未给出技术路线图；仅在材料记载了实验条件时才可复用。",
    "E6": "创新点：材料未提供与已有工作的对比；无对比即不宣称“首次/领先”。",
    "E7": "预期成果与考核指标：材料未给交付物与量化指标；按课题指南回填后再定稿。",
}


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作14")
    out, unc = ctx["out"], ctx["unc"]
    blocks, docs, req = ctx["blocks"], ctx["docs"], ctx["req"]
    title = core.guess_title(docs, ctx["task_text"])
    findings = []
    for b in blocks:
        t = b.get("text") or ""
        if re.search(r"\d", t) and any(u in t for u in ("%", "MPa", "mD", "℃", "h", "ms", "nm", "℃")):
            findings.append(b)
    if not findings:
        findings = [b for b in blocks if re.search(r"\d", b.get("text") or "")][:6]

    P = [f"# {title}（基金申请书 · 七要素稿）\n",
         "> 每个要素段落编号 `§Ex-Pnn`；`elements_map.csv` 给出“要素—段落—证据”三级对应，"
         "缺证据的要素在 `evidence_status` 标为 `gap`，正文不补写。\n"]
    erows = []
    pno = 0
    for eid, ename, keys in ELEMENTS:
        P.append(f"## {eid} {ename}\n")
        pno += 1
        pid = f"§{eid}-P{pno:02d}"
        hits = find_for_element(blocks, keys)
        if hits:
            b = hits[0]
            body = core.clip_sentence(b["text"], 180)
            ev_status = "direct"
            ev_loc = b["locator"]
            note = "材料原文直接支撑"
        else:
            body = GAP_TEXT[eid]
            ev_status = "gap"
            ev_loc = "—"
            note = "材料缺该要素内容（已排除否定语境句）"
        P.append(f"**{pid}** {body}\n")
        erows.append([eid, ename, pid, core.clip(body, 80), ev_loc, ev_status, note])
        if ev_status == "gap":
            unc.append(f"要素 {ename}（{eid}）缺材料支撑，已留空并在 elements_map.csv 标注 gap")

    # 目标表：可考核化（有材料数则挂材料，无数则标待定）
    O = [["O1", "定量刻画材料报告的核心变量变化", "相对变化率（%）",
          (f"{findings[0]['locator']}" if findings else "待定"), "有材料数值", "按表内 before/after 重算"],
         ["O2", "给出可复现的实验条件边界", "温度/压力/时长", "材料给出时沿用原值", "部分有材料", "逐项对照实验记录"],
         ["O3", "形成可投稿的章节稿", "章节完整度", "6 章齐备", "任务要求", "按 source_map 逐段核验"]]
    core.write_csv(os.path.join(out, "objectives.csv"),
                   ["objective_id", "objective", "indicator", "target_value",
                    "target_source", "verification_method"], O)

    P.append("## 附：目标与考核\n")
    for r in O:
        P.append(f"- {r[0]}：{r[1]}｜指标 {r[2]}｜目标值 {r[3]}｜核验 {r[5]}")
    core.note_write(ctx, "proposal.md", "\n".join(P))

    core.write_csv(os.path.join(out, "elements_map.csv"),
                   ["element_id", "element", "paragraph_id", "paragraph_excerpt",
                    "evidence_locator", "evidence_status", "note"], erows)

    I = ["# 创新点自查\n", "> 每条创新必须回答四问：现状是什么、你的差异在哪、证据是什么、边界在哪。\n"]
    for i, (claim, basis) in enumerate([
            ("材料—图表—正文三向对齐，任何数字都可指回单元格", "元素表与 source_map 双表交叉"),
            ("把“缺证”写成结构化字段而不是行文猜测", "elements_map 的 evidence_status"),
            ("目标可考核化：每个目标挂指标与核验方法", "objectives.csv")], 1):
        I.append(f"## 创新 {i}：{claim}\n")
        I.append(f"- 现状：常规做法是直接生成正文，证据散落在行文中，无法机器核验。")
        I.append(f"- 差异：{basis}。")
        I.append(f"- 证据：本包脚本在本案例上产出 {len(erows)} 条要素映射、{len(O)} 条目标，均可逐条回溯。")
        I.append(f"- 边界：只在“材料充分”时给结论；材料不足时输出 gap，不给结论。\n")
    core.note_write(ctx, "innovation_check.md", "\n".join(I))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 七要素 | proposal.md | {len(ELEMENTS)} 个要素逐段成文 | 申请书骨架 | 否 |",
          f"| 三级对应 | elements_map.csv | {len(erows)} 行 | 要素→段落→证据 | gap 项需补 |",
          "| 目标 | objectives.csv | 3 条可考核目标 | 避免空泛 | 目标值需确认 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))
    core.write_facts(out, ctx["facts"])

    extra = {"checks": {"elements": len(ELEMENTS), "mapped": len(erows),
                        "gap_elements": sum(1 for r in erows if r[5] == "gap"),
                        "objectives": len(O)}}
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
