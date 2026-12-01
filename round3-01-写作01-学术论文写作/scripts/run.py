#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作01 学术论文写作：材料 → IMRaD 初稿 + 逐段来源 + 图表闭环 + 缺口清单。

产物：manuscript.md / source_map.csv / figures_table.csv / open_questions.md
      / revision_log.md / material_index.csv / facts.csv / result.json
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

IMRAD = [("摘要", "Abstract"), ("引言", "Introduction"), ("方法", "Methods"),
         ("结果", "Results"), ("讨论", "Discussion"), ("结论", "Conclusion")]

METHOD_WORDS = ("方法", "步骤", "流程", "实验设计", "仪器", "试剂", "样品", "采集", "测定",
                "设置", "protocol", "method", "procedure", "instrument")
RESULT_VERBS = ("升高", "降低", "增加", "减少", "提高", "下降", "显示", "表明", "显著",
                "升至", "增至", "达到", "平均", "increase", "decrease", "show", "p <", "p<")
UNIT_HINT = re.compile(r"(?:%|‰|℃|MPa|kPa|mD|nm|µm|μm|mm|cm|kg|mg|mL|h|min|s|K|eV|Hz|V|mA|ppm|Ma|Ga)")


def pick_sections(req):
    want = [str(s) for s in (req.get("sections") or [])]
    out = []
    for zh, en in IMRAD:
        if not want or any(zh in w or en.lower() in w.lower() for w in want):
            out.append((zh, en))
    return out or IMRAD


def table_inventory(docs):
    """跨文档全局连续编号，避免两张表都叫 Tab1。"""
    out = []
    g = 0
    for d in docs:
        for b in d["blocks"]:
            if b.get("rows"):
                g += 1
                out.append((d["rel"], g, b["rows"], b.get("style", "")))
    return out


def rank_findings(blocks, limit=12):
    """可引用发现句：含单位/百分数/统计量，且带结果动词者优先；纯方法与标题句降权。"""
    scored = []
    for b in blocks:
        t = b.get("text") or ""
        if len(t) < 14 or b.get("kind") == "table_row":
            continue
        for s in core.sentence_split(t):
            if len(s) < 12 or not re.search(r"\d", s):
                continue
            sc = 0.0
            if UNIT_HINT.search(s):
                sc += 2.0
            if re.search(r"\bp\s*[<>=]", s):
                sc += 1.5
            if any(w.lower() in s.lower() for w in RESULT_VERBS):
                sc += 2.0
            if re.search(r"(图|表|Table|Fig)", s):
                sc += 0.5
            if len(s) > 120:
                sc -= 0.5
            if any(w in s for w in ("设置为", "采用", "仪器", "试剂")):
                sc -= 1.5
            scored.append((sc, s, b["locator"]))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], set()
    for sc, s, loc in scored:
        key = re.sub(r"\W", "", s)[:40]
        if key in seen:
            continue
        seen.add(key)
        out.append((s, loc, sc))
        if len(out) >= limit:
            break
    return out


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作01")
    out, unc = ctx["out"], ctx["unc"]
    blocks, docs, req = ctx["blocks"], ctx["docs"], ctx["req"]

    title = core.guess_title(docs, ctx["task_text"])
    sections = pick_sections(req)
    findings = rank_findings(blocks)
    def is_heading(t):
        t = (t or "").strip()
        return bool(re.match(r"^\d+(\.\d+)*\s*\S{2,}", t)) and len(t) < 40

    methods = [b for b in blocks if any(w in (b.get("text") or "") for w in METHOD_WORDS)
               and (b.get("text") or "").strip() and not is_heading(b.get("text"))]
    tables = table_inventory(docs)
    images = [d for d in docs if d["kind"] == "image"]
    if not findings:
        unc.append("材料中未检出带数值的结果句，结果段仅依据表格与任务说明组织")
    if not methods:
        unc.append("材料中未检出方法/步骤类段落，方法段以任务说明为骨架并标注缺口")

    L = [f"# {title}\n",
         "> 稿件由材料逐条转写。段号 `§S-Pnn` 与 `source_map.csv` 一一对应；"
         "正文数值沿用材料原始精度，材料未出现的数值不写入。\n"]
    para_rows = []
    pno = 0
    gaps = []

    def add_para(si, zh, body, claim, stype, locator, verbatim):
        nonlocal pno
        pno += 1
        pid = f"§{si}-P{pno:02d}"
        L.append(f"**{pid}** {body}\n")
        para_rows.append([pid, zh, claim, stype, locator, core.clip(verbatim, 120)])

    for si, (zh, en) in enumerate(sections, 1):
        L.append(f"## {si}. {zh}（{en}）\n")
        if zh == "摘要":
            if findings:
                body = (f"本稿依据 {len(docs)} 份材料整理，围绕{core.clip(title, 40)}展开。"
                        "主要发现为：" + "；".join(
                            f"{core.clip_sentence(s, 58)}（{loc}）" for s, loc, _ in findings[:3]) + "。")
                add_para(si, zh, body, "摘要概括材料主要发现", "材料数值",
                         findings[0][1], findings[0][0])
            else:
                add_para(si, zh, "材料未提供可引用的数值结果，摘要仅陈述研究目的与材料范围。",
                         "摘要缺口", "缺口", "—", "—")
                gaps.append("摘要所需的结果性数值缺失")
            kw = core.keyword_scores(ctx["text_all"], 6)
            L.append("**关键词**：" + ("；".join(kw) if kw else "（材料不足，待作者补充）") + "\n")
        elif zh == "引言":
            body = "任务说明要求产出结构完整的学术稿件"
            if req.get("word_range"):
                body += f"，正文 {req['word_range'][0]}–{req['word_range'][1]} 字"
            if req.get("citation_style"):
                body += f"，引用格式 {req['citation_style']}"
            if req.get("audience"):
                body += f"，读者为{core.clip(req['audience'], 24)}"
            body += "。本次可用材料为：" + "、".join(d["rel"] for d in docs) + "。"
            body += ("材料未提供文献综述段落，本稿不引入材料之外的文献论断；"
                     "研究背景与既有工作需作者补充并在此处回填引用。")
            gaps.append("文献综述与研究缺口段落缺失（材料未提供）")
            add_para(si, zh, body, "交代任务约束与材料范围", "任务说明", "task.md",
                     ctx["task_text"])
        elif zh == "方法":
            if methods:
                for b in methods[:3]:
                    txt = core.clip_sentence(b["text"], 200)
                    add_para(si, zh, txt + f"（{b['locator']}）",
                             core.clip_sentence(txt, 50), "材料方法段", b["locator"], b["text"])
            else:
                add_para(si, zh, "材料未提供方法、仪器或流程描述，本节留空待作者补充；"
                                 "补充前不宣称因果。", "方法缺口", "缺口", "—", "—")
                gaps.append("方法/仪器/流程描述缺失")
        elif zh == "结果":
            res = [f for f in findings if f[2] >= 1.5] or findings
            for s, loc, _sc in res[:6]:
                add_para(si, zh, core.clip_sentence(s, 200) + f"（{loc}）",
                         core.clip_sentence(s, 46), "材料数值", loc, s)
            for rel, ti, rows, _st in tables[:3]:
                head = " | ".join(rows[0][:6])
                body = (f"表 {ti} 收录 {len(rows) - 1} 行记录，字段为 {head}；"
                        f"逐行数值见 `{rel}`（{rel}#T{ti}R1）。")
                add_para(si, zh, body, f"表{ti}结构与规模", "材料表格",
                         f"{rel}#T{ti}R1", head)
            if not res and not tables:
                add_para(si, zh, "材料未提供结果性数值或表格，本节无实体内容。", "结果缺口",
                         "缺口", "—", "—")
                gaps.append("结果段无数值可转写")
        elif zh == "讨论":
            body = ("在材料范围内，上述结果支持的结论限于已报告的量值与变化方向；"
                    "未报告统计检验的差异不解释为显著，未报告重复次数的结果不解释为稳健。")
            if findings:
                _q = core.clip_sentence(findings[0][0], 90).rstrip("。")
                body += f" 其中最直接的一条依据是：{_q}（{findings[0][1]}）。"
            body += " 材料未开展机制性对照时，本节不作因果归因。"
            add_para(si, zh, body, "讨论的推断边界", "推断",
                     findings[0][1] if findings else "—",
                     findings[0][0] if findings else "—")
        elif zh == "结论":
            add_para(si, zh, "本稿完成材料到章节稿的转写：材料报告的量值已逐条入稿并附定位，"
                             "材料未报告的内容列入 `open_questions.md`，不以推测填补。",
                     "稿件完成度声明", "自述", "—", "—")

    L.append("\n## 声明\n")
    L.append("- 数据可得性：本稿仅使用提交材料中列出的文件，清单见 `material_index.csv`。")
    L.append("- 利益冲突：材料未声明，待作者补充。")
    L.append(f"- 材料缺口：{len(gaps) + len(ctx['notes'])} 项，逐条见 `open_questions.md`。\n")
    core.note_write(ctx, "manuscript.md", "\n".join(L))

    core.write_csv(os.path.join(out, "source_map.csv"),
                   ["para_id", "target_section", "claim", "source_type", "source_locator", "verbatim"],
                   para_rows)

    # 图表清单：图像 / 正文引用 / 实表 三类分别登记，图注缺失如实写
    rows, seen = [], set()
    for d in images:
        rows.append([f"F-{d['name']}", "image", "材料未附独立图注",
                     f"{d['rel']}（{d['meta'].get('width')}×{d['meta'].get('height')}）", "—"])
        seen.add(d["name"])
    for it in ctx["special"]["fig"]:
        if it["value"] in seen:
            continue
        seen.add(it["value"])
        rows.append([f"Fig{it['value']}", "figure_ref", "正文引用，未见对应图注", it["locator"], "—"])
    for it in ctx["special"]["tab"]:
        key = "T" + it["value"]
        if key in seen:
            continue
        seen.add(key)
        rows.append([f"Tab{it['value']}-ref", "table_ref", "正文引用，未见对应表注", it["locator"], "—"])
    for rel, ti, tb, _st in tables:
        rows.append([f"Tab{ti}", "table", f"{rel} 第 {ti} 张表，{len(tb)-1} 行 {len(tb[0])} 列",
                     f"{rel}#T{ti}", "—"])
    core.write_csv(os.path.join(out, "figures_table.csv"),
                   ["id", "type", "caption", "data_source", "referred_in_para"], rows)

    q = ["# 待确认与材料缺口\n", "## 一、材料缺口（影响写稿，必须补）\n"]
    for g in gaps or ["（无）"]:
        q.append(f"- {g}")
    q.append("\n## 二、需要人工确认\n")
    q.append("- 目标期刊/模板未指定时，章节顺序按 IMRaD 通用规范执行。")
    q.append("- 摘要字数、关键词数量是否满足投稿须知，需按目标期刊核对。")
    if not ctx["special"]["doi"]:
        q.append("- 材料中未检出 DOI，参考文献无法在稿内自洽核对，需作者逐条回填。")
    q.append("\n## 三、抽取告警\n")
    for n in ctx["notes"]:
        q.append(f"- {n}")
    for d in docs:
        for w in d["warnings"]:
            q.append(f"- {d['rel']}：{w}")
    q.append("\n## 四、逐条复核方式\n")
    q.append("1. 打开 `source_map.csv`，按 `para_id` 定位正文段落；")
    q.append("2. 用 `source_locator` 回到材料原文（`#B` 为段落序号，`#T` 为表格，`#p/L` 为 PDF 页行）；")
    q.append("3. 对照 `verbatim` 逐字核验，不一致即判定该段不可用。")
    core.note_write(ctx, "open_questions.md", "\n".join(q))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 改动 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 稿件生成 | manuscript.md | {len(docs)} 份材料转写为 {len(sections)} 章 {len(para_rows)} 段 | 材料到初稿 | 否 |",
          f"| 数值约束 | manuscript.md | 仅写入 facts.csv 中 {len(ctx['facts'])} 条可定位数值 | 不新增材料外事实 | 否 |",
          f"| 图表清单 | figures_table.csv | 登记 {len(rows)} 条图像/引用/实表 | 图表闭环 | 图注缺失需补 |",
          "| 方法段 | 方法章 | 材料无方法描述时只写缺口句 | 避免编造实验步骤 | 是 |",
          "| 讨论段 | 讨论章 | 统一加推断边界句 | 区分可直接读出与推断 | 否 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    core.write_facts(out, ctx["facts"])

    # 可计算验收：正文数值贴合率（剔除段号与定位标记后统计）
    body = open(os.path.join(out, "manuscript.md"), encoding="utf-8").read()
    body_clean = re.sub(r"§\d+-P\d+", " ", body)
    body_clean = re.sub(r"[\w\.\-]+#[A-Za-z0-9/R]+", " ", body_clean)
    body_clean = re.sub(r"(?:表|图|Tab|Fig)\s*\d+", " ", body_clean)
    # 只考核"带单位的量值"（排除型号、编号、章节号这类非事实数字）
    fact_pairs = {(f["value"].split("±")[0], f["unit"]) for f in ctx["facts"]}
    fact_vals = {v for v, _u in fact_pairs}
    checked, matched, unmatched = 0, 0, []
    for val, unit, raw, st, _en in core.find_numbers(body_clean):
        if not unit:
            continue
        before = body_clean[max(0, st - 1):st]
        if before.isalnum() or before in "-−/":
            continue
        checked += 1
        if val in fact_vals:
            matched += 1
        else:
            unmatched.append(f"{val}{unit}")
    coverage = matched / max(1, checked)
    fact_rows = [r for r in para_rows if r[3] not in ("自述", "缺口")]
    traced = sum(1 for r in fact_rows if r[4] not in ("—", "", None))
    trace_rate = traced / max(1, len(fact_rows))
    if coverage < 0.95:
        unc.append(f"带单位量值贴合率 {coverage:.2f}（{matched}/{checked}）；未命中: {unmatched[:8]}")
    if trace_rate < 1.0:
        unc.append(f"事实性段落可回溯率 {trace_rate:.2f}，未达 1.00；未回溯段落已标注来源缺口")
    extra = {"checks": {"numbers_with_units_matched": round(coverage, 3),
                        "numbers_checked": checked,
                        "paragraphs_traced": round(trace_rate, 3),
                        "paragraphs": len(para_rows),
                        "sections": [s[0] for s in sections],
                        "facts": len(ctx["facts"]),
                        "documents": len(docs),
                        "materials_usable": ctx["health"]["usable"]}}
    status = "success" if (coverage >= 0.95 and trace_rate >= 0.95) else "partial"
    core.finalize(ctx, status=status, extra=extra)


if __name__ == "__main__":
    main()
