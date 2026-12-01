#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作05 文献证据驱动写作：每个论断绑定证据，证据强度分级，缺口单列。

产物：draft.md / evidence_matrix.csv / gaps.md / revision_log.md / facts.csv / result.json
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

STRONG = ("显著", "p <", "p<", "n =", "n=", "平均", "%", "升高", "降低", "提高", "减少")
WEAK = ("可能", "推测", "提示", "或许", "有望", "预计", "may", "might", "suggest", "likely")


def strength_of(text):
    t = text or ""
    s = 0
    if re.search(r"\d", t):
        s += 1
    if re.search(r"(p\s*[<>=]|n\s*=)", t):
        s += 2
    if any(w in t for w in STRONG):
        s += 1
    if any(w.lower() in t.lower() for w in WEAK):
        s -= 1
    return "strong" if s >= 3 else ("moderate" if s >= 1 else "weak")


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作05")
    out, unc = ctx["out"], ctx["unc"]
    blocks, docs, req = ctx["blocks"], ctx["docs"], ctx["req"]

    # -------- 证据池：每条可引用原文一句，带定位与强度
    evidence = []
    for b in blocks:
        t = (b.get("text") or "").strip()
        if len(t) < 14 or b.get("kind") == "table_row":
            continue
        if t.startswith("#") or re.match(r"^\d+(\.\d+)*\s+\S{2,}$", t):
            continue
        for s in core.sentence_split(t):
            if len(s) < 14:
                continue
            evidence.append({"eid": "", "text": s, "locator": b["locator"],
                             "strength": strength_of(s), "doc": b["doc"]})
    for i, e in enumerate(evidence, 1):
        e["eid"] = f"E{i:03d}"
    if not evidence:
        unc.append("材料中未抽出可引用的证据句（可能全为表格或过短）")
    strong = [e for e in evidence if e["strength"] == "strong"]
    moderate = [e for e in evidence if e["strength"] == "moderate"]
    weak = [e for e in evidence if e["strength"] == "weak"]

    # -------- draft.md：论断—证据—强度 三段式，逐条挂证据号
    title = core.guess_title(docs, ctx["task_text"])
    L = [f"# {title}（证据驱动稿）\n",
         "> 每个论断句都以 `【E0xx】` 标注证据编号，编号对应 `evidence_matrix.csv` 与原文定位。"
         "无证据支撑的表述一律不写入本稿，统一进 `gaps.md`。\n",
         "## 1. 研究问题\n"]
    q = [e for e in evidence if any(k in e["text"] for k in ("目的", "问题", "目标", "假设", "aim", "objective"))]
    if q:
        L.append(f"材料所示的研究问题可归纳为：{core.clip_sentence(q[0]['text'], 120)}【{q[0]['eid']}】\n")
        qid = q[0]["eid"]
    else:
        L.append("材料未直接陈述研究问题；本节仅依据任务说明与材料主题推定，属**无直接证据**项。\n")
        qid = ""
        unc.append("研究问题缺少直接证据句，已标注为无证据项")

    L.append("## 2. 现有证据\n")
    rows = []
    k = 0
    for e in (strong + moderate)[:8]:
        k += 1
        claim = f"证据 {k}：{core.clip_sentence(e['text'], 110)}"
        L.append(f"- **C{k:02d}** {core.clip_sentence(e['text'], 150)}【{e['eid']}】"
                 f"（强度 {e['strength']}，`{e['locator']}`）")
        rows.append([f"C{k:02d}", "现有证据", claim, e["eid"], e["locator"],
                     core.clip(e["text"], 120), e["strength"], "direct"])
    L.append("")

    L.append("## 3. 证据强度评估\n")
    L.append(f"- 强证据 {len(strong)} 条（含统计量或显著性标记）、中等 {len(moderate)} 条、弱证据 {len(weak)} 条。")
    if not strong:
        L.append("- 本材料**没有任何**带统计量的断言，凡比较性结论都只能算中等证据。")
        unc.append("材料无统计量证据，比较性结论仅达中等强度")
    L.append("")

    L.append("## 4. 同量多值与空白（需人工确认口径）\n")
    conflict = []
    # 同一量在同一文档出现不同值 -> 潜在冲突
    doc_vals = {}
    for f in ctx["facts"]:
        if not f["unit"]:
            continue
        doc_vals.setdefault((f.get("source", ""), f["unit"]), []).append((f["value"], f["locator"]))
    for (doc, u), vals in doc_vals.items():
        uniq = sorted({v for v, _ in vals})
        if len(uniq) > 2 and u in ("%", "MPa", "℃", "mD"):
            conflict.append(f"- `{doc}` 中同一单位 `{u}` 出现 {len(uniq)} 个取值"
                            f"（{'、'.join(uniq[:6])}）：可能分属不同样品/不同统计口径，"
                            "本稿不据此判定矛盾，需人工确认后再引用。")
    L += conflict[:3] or ["- 未检出同量多值现象。"]
    L.append("")
    L.append("## 5. 结论（只在证据范围内）\n")
    if strong:
        L.append("在材料报告的量值范围内，可支持的结论是：" +
                 "；".join(core.clip_sentence(e["text"], 70) + f"【{e['eid']}】" for e in strong[:2]) + "。")
    else:
        L.append("材料未提供可支撑定量结论的证据，本稿不作结论性判断。")
    L.append("")
    core.note_write(ctx, "draft.md", "\n".join(L))

    core.write_csv(os.path.join(out, "evidence_matrix.csv"),
                   ["claim_id", "section", "claim", "evidence_id", "evidence_locator",
                    "verbatim", "strength", "support_type"], rows)

    # -------- gaps.md
    G = ["# 证据缺口与补证清单\n", "## 一、无法写入正文的论断（无证据）\n"]
    no_ev = ["- 研究背景与既有工作：材料未提供文献，无法生成带引用的背景段。",
             "- 与外部研究的对比：材料未给出对照实验或其他研究数据。"]
    if not strong:
        no_ev.append("- 任何“显著提升/显著差异”类表述：材料无统计检验，不得写入。")
    G += no_ev
    G.append("\n## 二、证据强度不足项\n")
    if weak:
        for e in weak[:5]:
            G.append(f"- `{e['eid']}`（{e['strength']}）{core.clip(e['text'], 70)} — `{e['locator']}`")
    else:
        G.append("- （无）")
    G.append("\n## 三、同量多值（需人工确认口径，暂不判定为冲突）\n")
    G += conflict or ["- （未检出）"]
    G.append("\n## 四、补证方式\n")
    G.append("1. 每个 `E0xx` 回到 `evidence_matrix.csv` 的 `evidence_locator` 核原文；")
    G.append("2. 缺口项若作者能补充文献/数据，按同一格式新增 E 编号后重跑，即可自动进正文；")
    G.append("3. 无法补证的，正文保持不写，宁缺不造。")
    core.note_write(ctx, "gaps.md", "\n".join(G))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 证据池 | evidence_matrix.csv | 抽取 {len(evidence)} 条证据句 | 论断可回溯 | 否 |",
          f"| 等级 | draft.md | 强 {len(strong)} / 中 {len(moderate)} / 弱 {len(weak)} | 区分证据强度 | 阈值需确认 |",
          f"| 无效论断 | gaps.md | 列出 {len(no_ev)} 类不可写内容 | 禁止无据写作 | 是 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))
    core.write_facts(out, ctx["facts"])

    extra = {"checks": {"evidence": len(evidence), "strong": len(strong),
                        "claims_in_draft": len(rows), "gaps": len(no_ev) + len(conflict),
                        "documents": len(docs)}}
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
