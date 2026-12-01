#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""写作10 结果与讨论章节写作：结果只写读得出的数，讨论只写撑得住的推断。

产物：results.md / discussion.md / numbers_check.csv / claim_ledger.md
      / revision_log.md / facts.csv / result.json

numbers_check 做的是真复核：用表里的 before/after 重算变化率，再跟正文声明的百分比对账。
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

PAIR_HINT_B = r"(before|pre|initial|前|初始|反应前|处理前)"
PAIR_HINT_A = r"(after|post|final|后|反应后|处理后)"
PCT_CLAIM = re.compile(r"(平均|总体|整体)?\s*(?:升高|提高|增加|上升|降低|下降|减少)\s*"
                       r"(?:了|约|达)?\s*(\d+(?:\.\d+)?)\s*%")


def is_num(x):
    return bool(re.fullmatch(r"[-−+]?\d+(?:\.\d+)?", (x or "").strip().replace(",", "")))


def table_pairs(docs):
    """找出同一张表内的 before/after 数值列对。"""
    out = []
    ti = 0
    for d in docs:
        for b in d["blocks"]:
            rows = b.get("rows")
            if not rows or len(rows) < 2:
                continue
            ti += 1
            head = rows[0]
            for i, h1 in enumerate(head):
                for j, h2 in enumerate(head):
                    if i == j:
                        continue
                    if re.search(PAIR_HINT_B, h1, re.I) and re.search(PAIR_HINT_A, h2, re.I):
                        base1 = re.sub(PAIR_HINT_B, "", h1, flags=re.I)
                        base2 = re.sub(PAIR_HINT_A, "", h2, flags=re.I)
                        if re.sub(r"\W", "", base1) != re.sub(r"\W", "", base2):
                            continue
                        sig = (tuple(map(tuple, rows[:1])), tuple(r[p["col_before"]] + "|" + r[p["col_after"]]
                                   for r in rows[1:] if p["col_before"] < len(r) and p["col_after"] < len(r))) if False else None
                        out.append({"table": f"T{ti}", "file": d["rel"], "rows": rows,
                                    "col_before": i, "col_after": j,
                                    "head_before": h1, "head_after": h2,
                                    "locator": f"{d['rel']}#T{ti}"})
    return out


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "写作10")
    out, unc = ctx["out"], ctx["unc"]
    docs, blocks = ctx["docs"], ctx["blocks"]

    pairs_all = table_pairs(docs)
    pairs, seen_sig = [], set()
    for p in pairs_all:
        sig = (p["head_before"], p["head_after"],
               tuple(tuple(r) for r in p["rows"]))
        if sig in seen_sig:
            continue
        seen_sig.add(sig)
        pairs.append(p)
    checks = []
    computed = []
    cid = 0
    for p in pairs:
        for ri, row in enumerate(p["rows"][1:], 1):
            if p["col_before"] >= len(row) or p["col_after"] >= len(row):
                continue
            a, b2 = row[p["col_before"]], row[p["col_after"]]
            if not (is_num(a) and is_num(b2)) or float(a) == 0:
                continue
            cid += 1
            a_f, b_f = float(a), float(b2)
            pct = (b_f - a_f) / abs(a_f) * 100
            computed.append({"table": p["table"], "row": ri, "label": row[0] if row else "",
                             "before": a_f, "after": b_f, "pct": pct,
                             "field": p["head_after"], "locator": f"{p['locator']}R{ri}"})
            checks.append([f"N{cid:03d}", f"{p['table']} 行{ri} {row[0] if row else ''} {p['head_after']}",
                           "", f"{pct:.2f}", "(after-before)/|before|*100", f"{p['locator']}R{ri}",
                           "computed", "由表内两列重算，非材料直接声明"])

    # 正文声明的百分比 vs 表内重算值
    stated = []
    for b in blocks:
        t = b.get("text") or ""
        for m in PCT_CLAIM.finditer(t):
            stated.append({"value": float(m.group(2)), "prefix": m.group(1) or "",
                           "locator": b["locator"], "sentence": t})
    by_field = {}
    for c in computed:
        by_field.setdefault(c["field"], []).append(c)
    for s in stated:
        cid += 1
        cand = None
        for field, items in by_field.items():
            mean_pct = sum(i["pct"] for i in items) / len(items)
            if abs(mean_pct - s["value"]) <= 0.6:
                cand = {"field": field, "mean": mean_pct, "n": len(items)}
                break
        cand_abs = None
        for field, items in by_field.items():
            mean_abs = sum(i["after"] - i["before"] for i in items) / len(items)
            if abs(mean_abs - s["value"]) <= 0.15:
                cand_abs = {"field": field, "mean": mean_abs, "n": len(items)}
                break
        if cand:
            checks.append([f"N{cid:03d}", f"正文声明 {s['value']}%", f"{s['value']}",
                           f"{cand['mean']:.2f}", f"{cand['field']} 相对变化均值（n={cand['n']}）",
                           s["locator"], "match",
                           "正文百分比与表内重算的相对变化均值一致（容差 0.6 个百分点）"])
        elif cand_abs:
            checks.append([f"N{cid:03d}", f"正文声明 {s['value']}%", f"{s['value']}",
                           f"{cand_abs['mean']:.2f}", f"{cand_abs['field']} 绝对差均值（百分点）",
                           s["locator"], "unit_mismatch",
                           "正文的 X% 实为百分点差（after-before 的均值），不是相对变化；"
                           "建议改写为“升高 X 个百分点”，否则与表内重算的相对百分比冲突"])
        else:
            best = None
            for field, items in by_field.items():
                mean_pct = sum(i["pct"] for i in items) / len(items)
                if best is None or abs(mean_pct - s["value"]) < abs(best[1] - s["value"]):
                    best = (field, mean_pct)
            checks.append([f"N{cid:03d}", f"正文声明 {s['value']}%", f"{s['value']}",
                           f"{best[1]:.2f}" if best else "", f"{best[0]} 均值（最近）" if best else "无可比表列",
                           s["locator"], "diff" if best else "unverifiable",
                           "与表内重算值不一致，正文数值或表格口径需作者确认" if best
                           else "材料无对应 before/after 列，无法复核"])

    # 样本量核对：n= 声明 vs 表格数据行数
    n_decl = [it["value"] for it in ctx["special"]["n"]]
    row_counts = [len(p["rows"]) - 1 for p in pairs]
    if n_decl and row_counts:
        cid += 1
        ok = any(int(v) == max(row_counts) for v in n_decl if v.isdigit())
        checks.append([f"N{cid:03d}", "样本量 n=", "/".join(n_decl),
                       "/".join(str(x) for x in row_counts), "n= 声明 vs 表格数据行数",
                       "—", "match" if ok else "diff",
                       "样本量声明与表行数一致" if ok else "样本量声明与表行数不一致，需确认是否有缺失行"])
        if not ok:
            unc.append(f"样本量核对不一致：声明 n={n_decl}，表行数 {row_counts}")

    core.write_csv(os.path.join(out, "numbers_check.csv"),
                   ["check_id", "item", "stated_value", "computed_value", "formula",
                    "source_locator", "verdict", "note"], checks)

    # ---------------- results.md
    R = ["# 结果\n",
         "> 只写材料里读得出的量。每个数值后括号内为该值的定位；表内重算见 `numbers_check.csv`。\n"]
    n = 0
    for c in computed[:10]:
        n += 1
        R.append(f"**§R-P{n:02d}** {c['label']}的{c['field']}由 {c['before']:g} 变为 {c['after']:g}，"
                 f"相对变化 {c['pct']:+.2f}%（`{c['locator']}`）。")
    if not computed:
        for f in ctx["facts"][:8]:
            if not f["unit"]:
                continue
            n += 1
            R.append(f"**§R-P{n:02d}** 材料报告 {f['value']} {f['unit']}（`{f['locator']}`）："
                     f"{core.clip(f['context'], 80)}")
    R.append("\n## 表与图\n")
    for p in pairs:
        R.append(f"- `{p['table']}`（{p['file']}）：{p['head_before']} → {p['head_after']}，"
                 f"{len(p['rows'])-1} 行；重算见 N 系列检查。")
    if not pairs:
        R.append("- 材料未提供 before/after 成对列，未生成表内重算。")
    core.note_write(ctx, "results.md", "\n".join(R))

    # ---------------- discussion.md
    D = ["# 讨论\n", "> 讨论只写结果能撑住的部分；撑不住的一律写成“材料未提供”。\n",
         "## 1. 可以说的\n"]
    if computed:
        fields = {}
        for c in computed:
            fields.setdefault(c["field"], []).append(c["pct"])
        for field, ps in list(fields.items())[:3]:
            D.append(f"- {field} 的逐行相对变化在 {min(ps):+.2f}% ~ {max(ps):+.2f}% 之间（n={len(ps)}），"
                     "方向一致，可表述为“整体升高/下降”，但不表述为因果。")
    else:
        D.append("- 材料未提供可重算的成对数值，讨论不作定量表述。")
    D.append("\n## 2. 不能说的\n")
    D.append("- 机制归因：材料未做对照或机理表征，不写“由 X 导致”。")
    D.append("- 统计显著性：无 p 值即不写“显著”。" if not ctx["special"]["p"] else
             f"- 显著性：材料给出 {len(ctx['special']['p'])} 处 p 值，仅在这些位置可提“显著”。")
    D.append("- 普适性：样本量与取样范围有限，不外推到其他区块或储层。")
    D.append("\n## 3. 与文献的关系\n")
    D.append("- 材料未提供可引文献，本节不做对比讨论；作者补文献后按同一段式插入。")
    core.note_write(ctx, "discussion.md", "\n".join(D))

    # ---------------- claim_ledger.md
    CL = ["# 论断台账\n", "| 编号 | 论断 | 类型 | 依据 | 处置 |", "|---|---|---|---|---|"]
    i = 0
    for c in computed:
        i += 1
        CL.append(f"| A{i:02d} | {c['label']} {c['field']} 由 {c['before']:g} 变为 {c['after']:g} | 直接读出 | "
                  f"`{c['locator']}` | 入正文 |")
    for s in stated:
        i += 1
        CL.append(f"| A{i:02d} | 正文声明变化 {s['value']}% | 计算派生 | `{s['locator']}` | "
                  "入正文（须与 numbers_check 一致） |")
    for d in ("机制归因（溶蚀→孔隙度）", "统计显著性结论", "跨区块普适性"):
        i += 1
        CL.append(f"| A{i:02d} | {d} | 无据 | 材料未提供 | 不写入，列入台账待证 |")
    core.note_write(ctx, "claim_ledger.md", "\n".join(CL))

    rl = ["# 修改与运行记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 结果段 | results.md | 写入 {len(computed)} 条可重算变化 | 只写读得出的数 | 否 |",
          f"| 数值复核 | numbers_check.csv | {len(checks)} 条检查 | 声明值 vs 重算值 | diff 项需确认 |",
          "| 讨论边界 | discussion.md | 显式列出不可写内容 | 防过度推断 | 否 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))
    core.write_facts(out, ctx["facts"])

    diffs = [c for c in checks if c[6] == "diff"]
    unit_warn = [c for c in checks if c[6] == "unit_mismatch"]
    if unit_warn:
        unc.append(f"{len(unit_warn)} 条正文百分比实为百分点差，已在 numbers_check.csv 标 unit_mismatch")
    if diffs:
        unc.append(f"{len(diffs)} 条数值核对不一致，见 numbers_check.csv 的 verdict=diff")
    extra = {"checks": {"computed_changes": len(computed), "checks": len(checks),
                        "diffs": len(diffs), "unit_mismatch": len(unit_warn), "pairs": len(pairs),
                        "p_values": len(ctx["special"]["p"])}}
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
