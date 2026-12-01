#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作12 学术翻译与双语写作：术语锁定 + 分段对齐 + 数字/术语 QC。

产物：glossary.csv / translation.md / bilingual.json / bilingual.md / diff.md / qc.json
      / revision_log.md / result.json

两段式：
  --stage init   切分原文、抽术语候选、写 translation.md 骨架（供逐段填入译文）
  --stage qc     解析 translation.md 的译文段，生成对齐、差异与质量指标
  --stage all    先 init，若 translation.md 已有非空译文再跑 qc（默认）
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

PAIR_RES = [
    re.compile(r"([\u4e00-\u9fa5]{2,12})\s*[（(]\s*([A-Za-z][A-Za-z\- ]{2,40})\s*[)）]"),
    re.compile(r"([A-Za-z][A-Za-z\- ]{2,40})\s*[（(]\s*([\u4e00-\u9fa5]{2,12})\s*[)）]"),
]
NUM_WORDS = {"one": "1", "two": "2", "three": "3", "four": "4", "five": "5", "six": "6",
             "seven": "7", "eight": "8", "nine": "9", "ten": "10", "eleven": "11", "twelve": "12",
             "single": "1", "double": "2", "triple": "3"}


def nums_in(text):
    """提取数值：阿拉伯数字 + 英文数词（six -> 6），保证跨语言可比。"""
    out = [m.group(0) for m in re.finditer(r"\d+(?:\.\d+)?", text or "")]
    for w, d in NUM_WORDS.items():
        if re.search(r"\b" + w + r"\b", (text or ""), re.I):
            out.append(d)
    return out


SEG_RE = re.compile(r"^\**\s*\[?(S\d{2,4})\]?\**\s*[:：]?\s*(.*)$")


def lang_of(text):
    cn = len(re.findall(r"[\u4e00-\u9fa5]", text or ""))
    en = len(re.findall(r"[A-Za-z]", text or ""))
    if cn > en * 2:
        return "zh"
    if en > cn * 2:
        return "en"
    return "mixed"


def segments(blocks):
    segs = []
    n = 0
    for b in blocks:
        t = (b.get("text") or "").strip()
        if len(t) < 4 or b.get("kind") == "table_row":
            continue
        if re.match(r"^#{1,6}\s", t):
            continue
        for s in core.sentence_split(t):
            s = s.strip()
            if len(s) < 8 and not re.search(r"\d", s):
                continue
            if s.lower() in ("abstract", "keywords", "摘要", "关键词", "references"):
                continue
            n += 1
            segs.append({"id": f"S{n:02d}", "source": s, "locator": b["locator"]})
    return segs


def harvest_pairs(blocks):
    pairs = {}
    for b in blocks:
        t = b.get("text") or ""
        for rx in PAIR_RES:
            for m in rx.finditer(t):
                a, c = m.group(1).strip(), m.group(2).strip()
                k = a.lower()
                if k not in pairs:
                    pairs[k] = {"term_src": a, "term_tgt": c, "locator": b["locator"],
                                "source": "材料给定"}
    return pairs


def parse_translation(path, segs):
    got = {}
    if not os.path.isfile(path):
        return got
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            m = SEG_RE.match(line.strip())
            if not m:
                continue
            body = m.group(2).strip()
            body = re.sub(r"^(?:译文|target)\s*[:：]\s*", "", body)
            if body and not body.startswith("（"):
                got[m.group(1)] = body
    return got


def main():
    stage = "all"
    argv = list(sys.argv[1:])
    if "--stage" in argv:
        i = argv.index("--stage")
        stage = argv[i + 1]
        del argv[i:i + 2]
    args = core.main_args(argv)
    ctx = core.bootstrap(args, "写作12")
    out, unc = ctx["out"], ctx["unc"]
    blocks = ctx["blocks"]
    src_lang = lang_of(ctx["text_all"])
    tgt_lang = "en" if src_lang == "zh" else "zh"
    segs = segments(blocks)
    if not segs:
        unc.append("未切出任何可翻译句段，材料可能为空或不可解析")
        core.finalize(ctx, status="cannot_determine")
        return

    # ---------------- glossary.csv
    pairs = harvest_pairs(blocks)
    terms = []
    for g in core.keyword_scores(ctx["text_all"], 24):
        is_cn = bool(re.fullmatch(r"[\u4e00-\u9fa5]+", g))
        hit = pairs.get(g.lower()) or next(
            (v for v in pairs.values()
             if v["term_tgt"].lower() == g.lower() or v["term_src"].lower() == g.lower()), None)
        if src_lang == "zh":
            src_t = hit["term_src"] if hit else (g if is_cn else "")
            tgt_t = hit["term_tgt"] if hit else ("" if is_cn else g)
        else:
            src_t = hit["term_src"] if hit else ("" if is_cn else g)
            tgt_t = hit["term_tgt"] if hit else (g if is_cn else "")
        terms.append([src_t or g, tgt_t, hit["locator"] if hit else "候选",
                      "材料给定" if hit else "待定", "必须逐段一致"])
    for k, v in pairs.items():
        if not any(t[0].lower() == k or t[1].lower() == k for t in terms):
            terms.append([v["term_src"], v["term_tgt"], v["locator"], "材料给定", "必须逐段一致"])
    core.write_csv(os.path.join(out, "glossary.csv"),
                   ["term_src", "term_tgt", "evidence_locator", "status", "constraint"], terms)

    # ---------------- translation.md 骨架 / 已有译文
    tpath = os.path.join(out, "translation.md")
    got = parse_translation(tpath, segs) if stage in ("qc", "all") else {}
    if stage == "qc" and not got:
        unc.append("translation.md 中未解析到任何 Sxx 译文行，QC 无对象")
    if stage in ("init", "all") and not os.path.isfile(tpath):
        L = [f"# 译文（{src_lang} → {tgt_lang}）\n",
             "> 每段格式：`**Sxx** 译文`。Sxx 与原文句段一一对应，不得增删编号。",
             "> 术语一律按 `glossary.csv` 的 `term_tgt`；数字、单位、样本量、引用标记原样保留。\n"]
        for s in segs:
            L.append(f"**{s['id']}** （待译）原文：{s['source']}")
        core.note_write(ctx, "translation.md", "\n".join(L))
        unc.append("translation.md 已生成骨架，译文需逐段填入后再次运行 --stage qc")

    tgt = got or {}

    # ---------------- bilingual.json
    bi = []
    for s in segs:
        target = tgt.get(s["id"], "")
        s_nums = nums_in(s["source"])
        t_nums = nums_in(target)
        bi.append({"id": s["id"], "source": s["source"], "target": target,
                   "locator": s["locator"], "translated": bool(target),
                   "numbers_source": s_nums, "numbers_target": t_nums,
                   "numbers_preserved": sorted(set(s_nums)) == sorted(set(t_nums)) if target else None,
                   "len_ratio": round(len(target) / max(1, len(s["source"])), 2) if target else None})
    done = sum(1 for x in bi if x["translated"])
    core.write_json(os.path.join(out, "bilingual.json"),
                    {"direction": f"{src_lang}->{tgt_lang}", "segments": bi,
                     "count": len(bi), "translated": done,
                     "alignment_rule": "按 Sxx 编号对齐，编号即 locator 顺序"})

    # ---------------- bilingual.md
    B = ["# 双语对照\n", f"方向：{src_lang} → {tgt_lang}；句段 {len(bi)} 条，已译 {done} 条。\n",
         "| # | 原文 | 译文 | 定位 | 数字 |", "|---|---|---|---|---|"]
    for x in bi:
        B.append(f"| {x['id']} | {core.clip(x['source'], 60)} | {core.clip(x['target'], 60) or '—'} | "
                 f"`{x['locator']}` | {'✓' if x['numbers_preserved'] else ('—' if x['numbers_preserved'] is None else '✗')} |")
    core.note_write(ctx, "bilingual.md", "\n".join(B))

    # ---------------- QC
    qc = {"direction": f"{src_lang}->{tgt_lang}", "segments": len(bi), "translated": done}
    qc["completeness"] = round(done / max(1, len(bi)), 3)
    num_checks = [x for x in bi if x["translated"]]
    qc["number_preservation"] = round(
        sum(1 for x in num_checks if x["numbers_preserved"]) / max(1, len(num_checks)), 3)
    # 术语一致性：译文段中是否出现 glossary 的目标词（有目标词时）
    fixed = [(t[0], t[1]) for t in terms if t[3] == "材料给定" and t[0] and t[1]]
    term_ok, term_total = 0, 0
    for x in num_checks:
        for src_t, tgt_t in fixed:
            if src_t in x["source"]:
                term_total += 1
                if tgt_t.lower() in x["target"].lower():
                    term_ok += 1
    qc["term_consistency"] = round(term_ok / term_total, 3) if term_total else None
    qc["term_pairs_fixed"] = len(fixed)
    untranslated = [x["id"] for x in bi if not x["translated"]]
    qc["untranslated_ids"] = untranslated[:20]
    # 中文残留（译入英文时）
    if tgt_lang == "en":
        leak = [x["id"] for x in num_checks if len(re.findall(r"[\u4e00-\u9fa5]", x["target"])) > 2
                and not re.search(r"[（(][\u4e00-\u9fa5]{2,8}[)）]", x["target"])]
        qc["cjk_leak_ids"] = leak[:20]
    else:
        leak = [x["id"] for x in num_checks if len(re.findall(r"[A-Za-z]", x["target"])) > 30]
        qc["english_leak_ids"] = leak[:20]
    # 长度比异常
    ratios = [x["len_ratio"] for x in num_checks if x["len_ratio"]]
    qc["len_ratio_median"] = round(sorted(ratios)[len(ratios) // 2], 2) if ratios else None
    qc["len_ratio_outliers"] = [x["id"] for x in num_checks
                                if x["len_ratio"] and (x["len_ratio"] < 0.25 or x["len_ratio"] > 4.0)]
    qc["status"] = ("pass" if (qc["completeness"] >= 0.98 and qc["number_preservation"] >= 0.99
                               and not qc.get("cjk_leak_ids") and not qc.get("english_leak_ids"))
                    else "needs_work")
    core.write_json(os.path.join(out, "qc.json"), qc)

    # ---------------- diff.md
    D = ["# 差异与复核清单\n", "## 一、量化指标\n",
         f"- 句段完成度：{qc['completeness']:.2%}（{done}/{len(bi)}）",
         f"- 数字保留率：{qc['number_preservation']:.2%}（逐段比对原文数字集合）",
         f"- 术语一致率：{('%.2f%%' % (qc['term_consistency'] * 100)) if qc['term_consistency'] is not None else '无可核术语'}",
         f"- 长度比中位数：{qc['len_ratio_median']}",
         f"- 判定：**{qc['status']}**\n",
         "## 二、逐条差异\n"]
    n_diff = 0
    for x in bi:
        probs = []
        if not x["translated"]:
            probs.append("未译")
        if x["translated"] and not x["numbers_preserved"]:
            probs.append(f"数字不一致 原={x['numbers_source']} 译={x['numbers_target']}")
        if x["translated"] and x["len_ratio"] and (x["len_ratio"] < 0.25 or x["len_ratio"] > 4.0):
            probs.append(f"长度比异常 {x['len_ratio']}")
        if probs:
            n_diff += 1
            D.append(f"- `{x['id']}`（`{x['locator']}`）：" + "；".join(probs))
    if not n_diff:
        D.append("- （无）")
    D.append("\n## 三、术语表执行情况\n")
    if fixed:
        D += ["| 原文术语 | 规定译法 | 出现段 |", "|---|---|---|"]
        for src_t, tgt_t in fixed[:20]:
            ids = ",".join(x["id"] for x in bi if src_t in x["source"]) or "—"
            D.append(f"| {src_t} | {tgt_t} | {ids} |")
    else:
        D.append("- 材料未给出成对术语，译名需人工确认后回填 `glossary.csv`。")
    core.note_write(ctx, "diff.md", "\n".join(D))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 句段切分 | bilingual.json | {len(bi)} 段 | 逐句对齐 | 否 |",
          f"| 术语 | glossary.csv | {len(terms)} 条，其中材料给定 {len(fixed)} 条 | 译名锁定 | 未定项需确认 |",
          f"| 译文 | translation.md | 已填 {done} 段 | 逐段翻译 | 未译段需补 |",
          f"| QC | qc.json | 数字保留 {qc['number_preservation']:.0%} | 防漏译漏数 | 是 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    extra = {"checks": qc}
    if qc["completeness"] < 0.98:
        unc.append(f"译文完成度 {qc['completeness']:.2%}：需逐段补译后重跑 --stage qc")
    if qc["number_preservation"] < 1.0 and done:
        unc.append(f"数字保留率 {qc['number_preservation']:.2%}：见 diff.md 逐条差异")
    status = "success" if qc["status"] == "pass" and not unc else "partial"
    core.finalize(ctx, status=status, extra=extra)


if __name__ == "__main__":
    main()
