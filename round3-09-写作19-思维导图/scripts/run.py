#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作19 思维导图：材料 → 可编辑导图（mmd/json/svg/png）+ 节点证据表。

产物：mindmap.mmd / mindmap.json / mindmap.png / mindmap.svg / node_evidence.csv
      / revision_log.md / material_index.csv / result.json
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
import render

BRANCHES = [
    ("研究问题", ("问题", "目的", "目标", "假设", "是否", "如何", "question", "aim", "objective")),
    ("材料与方法", ("方法", "步骤", "样品", "仪器", "设置", "流程", "测定", "采用", "注入", "实验",
                    "method", "sample", "procedure")),
    ("结果与证据", ("结果", "显示", "表明", "升高", "降低", "提高", "显著", "result", "show")),
    ("局限与缺口", ("未", "缺乏", "无法", "局限", "不确定", "limitation", "unknown", "not")),
    ("结论与下一步", ("结论", "因此", "综上", "后续", "下一步", "补充", "建立", "计划", "需要",
                      "conclusion", "therefore", "next", "future")),
]


def match_branch(text):
    """按命中数打分选分支；结果类句子只有在无更强方法线索时才归结果。"""
    low = (text or "").lower()
    best, best_score = None, 0.0
    for name, keys in BRANCHES:
        hits = sum(1 for k in keys if k.lower() in low)
        if hits == 0:
            continue
        score = float(hits)
        if name == "结果与证据" and re.search(r"\d", low):
            score += 0.6 * sum(1 for k in ("升高", "降低", "提高", "显著", "p <", "p<", "%")
                               if k in low)
        if name == "研究问题":
            score += 0.8 * sum(1 for k in ("是否", "如何", "核心问题", "本研究") if k in low)
        if name == "局限与缺口" and ("未" in low or "无法" in low):
            score += 0.8
        if score > best_score:
            best, best_score = name, score
    return best


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作19")
    out, unc = ctx["out"], ctx["unc"]
    blocks, docs = ctx["blocks"], ctx["docs"]

    title = core.guess_title(docs, ctx["task_text"])
    root = {"id": "N00", "label": core.clip_sentence(title, 40), "children": [], "evidence": []}
    buckets = {name: [] for name, _ in BRANCHES}
    for b in blocks:
        t = b.get("text") or ""
        if len(t) < 8:
            continue
        br = match_branch(t)
        if br:
            buckets[br].append(b)

    ev_rows = []
    nid = 0

    def next_id():
        nonlocal nid
        nid += 1
        return f"N{nid:02d}"

    for name, _keys in BRANCHES:
        items = buckets[name]
        if not items:
            continue
        branch = {"id": next_id(), "label": name, "children": [], "evidence": []}
        seen = set()
        for b in items:
            s = core.clip_sentence(b["text"], 60)
            key = re.sub(r"\W", "", s)[:24]
            if key in seen or len(s) < 6:
                continue
            seen.add(key)
            child = {"id": next_id(), "label": s, "children": [],
                     "evidence": [b["locator"]]}
            branch["children"].append(child)
            ev_rows.append([child["id"], s, "事实/原文", b["locator"], b["doc"], b.get("kind", "")])
            if len(branch["children"]) >= 6:
                break
        if branch["children"]:
            ev_rows.insert(0, [branch["id"], name, "归类", "—", "—", "branch"])
            root["children"].append(branch)

    if not root["children"]:
        root["children"].append({"id": next_id(), "label": "材料未提供可分层内容",
                                 "children": [], "evidence": []})
        unc.append("材料中未识别出可归类的节点，导图仅有根节点")

    core.write_json(os.path.join(out, "mindmap.json"),
                    {"title": title, "root": root,
                     "legend": {"branch": "一级分支（按语义归并）", "leaf": "原文可定位节点",
                                "evidence_rule": "leaf 的 evidence 即其 locator"}})

    # ---- mermaid（可编辑、可直接渲染）
    mm = ["mindmap", f"  root(('{title[:30]}'))"]
    for br in root["children"]:
        mm.append(f"    {br['id']}[{br['label']}]")
        for ch in br["children"]:
            safe = re.sub(r"[\[\]\(\)\{\}\"'`]", " ", ch["label"]).strip()
            mm.append(f"      {ch['id']}[{safe[:50]}]")
    core.note_write(ctx, "mindmap.mmd", "\n".join(mm))

    # ---- 证据表
    core.write_csv(os.path.join(out, "node_evidence.csv"),
                   ["node_id", "label", "node_type", "locator", "source_file", "block_kind"],
                   ev_rows)

    # ---- 预览：SVG 始终生成；PNG 走渲染链
    render.svg_mindmap(root, os.path.join(out, "mindmap.svg"), title=title)
    ok, engine, note = render.render_mindmap_png(root, os.path.join(out, "mindmap.png"), title=title)
    if not ok:
        unc.append(f"mindmap.png 渲染失败：{note}")
    elif note:
        unc.append(f"mindmap.png 由 {engine} 渲染：{note}")

    rl = ["# 导图生成记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 节点抽取 | mindmap.json | 生成 {len(ev_rows)} 个节点/分支 | 材料到结构 | 否 |",
          f"| 归类 | 一级分支 | 按语义关键词归并为 {len(root['children'])} 支 | 避免层级交叉 | 归并口径需确认 |",
          f"| 渲染 | mindmap.png | {engine} | 提供可看图 | {"是" if note else "否"} |",
          "| 证据 | node_evidence.csv | 每个叶子节点挂 locator | 可追溯 | 否 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    leaf_total = sum(len(br["children"]) for br in root["children"])
    covered = sum(1 for r in ev_rows if r[0] != "N00" and r[3] not in ("—", ""))
    extra = {"checks": {"nodes": len(ev_rows), "branches": len(root["children"]),
                        "leaves": leaf_total, "png_engine": engine,
                        "node_evidence_coverage": round(covered / max(1, len(ev_rows)), 3)}}
    if leaf_total == 0:
        core.finalize(ctx, status="cannot_determine", extra=extra)
        return
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
