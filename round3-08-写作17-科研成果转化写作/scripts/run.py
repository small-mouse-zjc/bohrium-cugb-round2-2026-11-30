#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作17 科研成果转化写作：把研究结论翻成对象语言，并给每条说法划边界。

产物：translation_brief.md / claim_evidence.csv / boundaries.md / revision_log.md / result.json
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

AUDIENCE = {"企业": ("工程可行性、成本、交付周期", "能省多少、多久见效"),
            "投资": ("市场规模、壁垒、团队", "为什么是现在、为什么是你们"),
            "政府": ("政策契合、公共效益、可复制性", "解决什么公共问题"),
            "公众": ("与生活的关系、风险", "对我有什么影响")}


def guess_audience(task_text):
    for k in AUDIENCE:
        if k in (task_text or ""):
            return k
    for k, v in (("product", "企业"), ("business", "企业"), ("investor", "投资")):
        if k in (task_text or "").lower():
            return v
    return "企业"


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作17")
    out, unc = ctx["out"], ctx["unc"]
    blocks, docs = ctx["blocks"], ctx["docs"]
    title = core.guess_title(docs, ctx["task_text"])
    aud = guess_audience(ctx["task_text"])

    # ---------- 抽取可转化的事实（带数值优先）
    facts = []
    for b in blocks:
        t = (b.get("text") or "").strip()
        if len(t) < 12 or t.startswith("#"):
            continue
        if re.match(r"^(采用|使用|实验设置|方法|步骤)", t) and not re.search(r"(升高|提高|降低|达到)", t):
            continue
        for s in core.sentence_split(t):
            if len(s) < 12:
                continue
            if s.rstrip().endswith(("？", "?", "：", ":")):
                continue
            if re.search(r"(是否|如何|为什么|能否)", s) and not any(
                    u for _v, u, _r, _s, _e in core.find_numbers(s) if u):
                continue
            if re.match(r"^(采用|使用|实验设置)", s) and not re.search(r"(升高|提高|降低|达到)", s):
                continue
            has_num = any(u for _v, u, _r, _s, _e in core.find_numbers(s) if u)
            facts.append({"text": s, "locator": b["locator"], "num": has_num})
    facts.sort(key=lambda x: (not x["num"], -len(x["text"])))
    if not facts:
        unc.append("材料中未抽出可转化的事实句")
        core.finalize(ctx, status="cannot_determine")
        return

    # ---------- claim_evidence.csv：每条对外说法都要有技术底座与可量化性判断
    def lay_version(t):
        """把研究表述压成对象能听懂的一句：指标 + 方向 + 量值 + 适用条件。"""
        m = re.search(r"([\u4e00-\u9fa5A-Za-z0-9\-]{2,14})(?:平均|总体)?"
                      r"(升高|提高|增加|上升|降低|下降|减少)(?:了|约|达)?\s*(\d+(?:\.\d+)?)\s*(%|个百分点|倍)?", t)
        if m:
            unit = m.group(4) or ""
            return f"{m.group(1)}{m.group(2)}{m.group(3)}{unit}（实验条件下，非现场工况）"
        m2 = re.search(r"由\s*(-?\d+(?:\.\d+)?)\s*(?:[A-Za-z%µμ/]+)?\s*升[至到]\s*(-?\d+(?:\.\d+)?)", t)
        if m2:
            return f"典型样品指标由 {m2.group(1)} 升至 {m2.group(2)}（单样品结果，不代表总体）"
        return core.clip_sentence(t, 70)

    rows = []
    for i, f in enumerate(facts[:10], 1):
        quant = "可量化" if f["num"] else "定性"
        support = "direct" if f["num"] else "weak"
        rows.append([f"K{i:02d}", lay_version(f["text"]),
                     core.clip_sentence(f["text"], 120), f["locator"], support, quant,
                     "技术说明/公开报道可用" if f["num"] else "仅限背景描述，不进对外主张"])
    core.write_csv(os.path.join(out, "claim_evidence.csv"),
                   ["claim_id", "claim_lay", "technical_basis", "evidence_locator",
                    "support", "quantifiability", "allowed_use"], rows)

    # ---------- translation_brief.md
    key, question = AUDIENCE.get(aud, AUDIENCE["企业"])
    B = [f"# 成果转化说明（对象：{aud}）\n",
         f"> 对象关心：{key}；他们真正会问：{question}。\n",
         "## 1. 一句话价值\n"]
    top = [r for r in rows if r[4] == "direct"][:2]
    if top:
        B.append(f"- 我们在{core.clip(title, 30)}上获得了可复核的实测结果："
                 f"{top[0][1]}（依据 `{top[0][3]}`）。")
    else:
        B.append("- 现有材料只有定性描述，暂无可对外宣称的量化结果。")
        unc.append("无可量化的对外价值主张")
    B.append("\n## 2. 技术要点（对内讲清，对外少讲）\n")
    for r in rows[:6]:
        B.append(f"- **{r[0]}** {r[1]}｜技术依据：`{r[3]}`｜{r[5]}｜{r[6]}")
    B.append("\n## 3. 对象语言的改写规则\n")
    B.append("| 研究表述 | 对外表述 | 禁止说法 |")
    B.append("|---|---|---|")
    B.append("| 相对变化 +X% | 同等条件下指标提升 X%（注明测试条件） | “提升数倍”“行业领先” |")
    B.append("| 实验室条件（温度/压力/尺度） | 明确标注适用工况 | 隐去条件直接外推现场 |")
    B.append("| 未做定量分析 | “机制已初步识别，定量仍在校验” | “已验证机理” |")
    B.append("\n## 4. 常见误用\n")
    B.append("- 把“平均升高 X 个百分点”写成“提升 X%”，量纲错位；")
    B.append("- 把单样品结果写成产品性能；")
    B.append("- 用未披露样本量的数据支撑商务承诺。")
    core.note_write(ctx, "translation_brief.md", "\n".join(B))

    # ---------- boundaries.md
    BD = ["# 对外表述边界\n", "## 一、不能说的（缺证据）\n"]
    no_ev = []
    if not ctx["special"]["p"]:
        no_ev.append("- 任何“显著优于/显著提升”的表述：材料无统计检验。")
    if len(ctx["facts"]) < 20:
        no_ev.append("- 任何“在多种工况下稳定”的表述：材料样本与工况覆盖不足。")
    no_ev.append("- 任何“已产业化/已规模化验证”的表述：材料无中试或现场数据。")
    BD += no_ev
    BD.append("\n## 二、可以说但必须带条件的\n")
    for r in rows[:4]:
        if r[4] == "direct":
            BD.append(f"- “{r[1]}” —— 仅在原文条件（`{r[3]}`）下成立，对外须同步给出条件。")
    if not any(r[4] == "direct" for r in rows[:4]):
        BD.append("- （暂无可带条件对外的主张）")
    BD.append("\n## 三、改写对照\n")
    BD.append("| 原表述 | 风险 | 建议改写 |")
    BD.append("|---|---|---|")
    BD.append("| 孔隙度升高 2.3% | 未说明是百分点还是相对值 | 孔隙度提高 2.3 个百分点（相对 +24.5%，见重算表） |")
    BD.append("| 渗透率提高 18.6% | 单点值当作总体 | 样品 S2 渗透率由 0.86 升至 1.02 mD（+18.6%） |")
    BD.append("| 溶蚀是主控机制 | 无矿物定量 | 初步判断溶蚀为主要机制，定量待 XRD/CT 验证 |")
    BD.append("\n## 四、复核动作\n")
    BD.append("1. 每条对外句在 `claim_evidence.csv` 找到 `claim_id`；")
    BD.append("2. `support=weak` 的一律降级为背景描述；")
    BD.append("3. 数值必须与源材料同值同单位，改口径须同时改表述。")
    core.note_write(ctx, "boundaries.md", "\n".join(BD))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 主张表 | claim_evidence.csv | {len(rows)} 条 | 说法挂依据 | 否 |",
          "| 对象语言 | translation_brief.md | 按对象重写 | 提升可用性 | 对象是否准确需确认 |",
          f"| 边界 | boundaries.md | 列出 {len(no_ev)} 类禁语 | 防夸大 | 是 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    extra = {"checks": {"claims": len(rows), "audience": aud,
                        "direct_claims": sum(1 for r in rows if r[4] == "direct"),
                        "forbidden": len(no_ev)}}
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
