#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阅读02 科研图表解析：原图登记 + 原表逐格结构化 + 证据链 + 三档判读。

产物：figures.json / chart_data.csv / table_data.csv / evidence.json
      / reading_report.md / revision_log.md / material_index.csv / result.json

原则：只转写材料里真实存在的东西。图像未给像素/未给刻度时，只登记缺口，不构造数据点。
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

CAP_RE = re.compile(r"^(?:图|Figure|Fig\.?)\s*(\d+[a-zA-Z]?)\s*[\.:：]?\s*(.*)$")
TAB_CAP_RE = re.compile(r"^(?:表|Table)\s*(\d+[a-zA-Z]?)\s*[\.:：]?\s*(.*)$")
UNIT_IN_HEAD = re.compile(r"[\(（\[]\s*([^\)）\]]{1,12})\s*[\)）\]]|/\s*([A-Za-zµμ%‰℃]{1,10})$")


def head_unit(h):
    h = h or ""
    m = re.search(r"/\s*([A-Za-zµμ%‰℃]{1,10})\s*$", h)
    if m:
        return m.group(1)
    m = re.search(r"[\(（\[]\s*([^\)）\]]{1,12})\s*[\)）\]]", h)
    return m.group(1).strip() if m else ""


def is_number(x):
    x = (x or "").strip().replace(",", "")
    return bool(re.fullmatch(r"[-−+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", x))


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "阅读02")
    out, unc = ctx["out"], ctx["unc"]
    docs, blocks = ctx["docs"], ctx["blocks"]

    images = [d for d in docs if d["kind"] == "image"]
    captions = []
    for b in blocks:
        m = CAP_RE.match((b.get("text") or "").strip())
        if m:
            captions.append({"fig_id": m.group(1), "caption": m.group(2).strip(),
                             "locator": b["locator"]})
    tab_caps = []
    for b in blocks:
        m = TAB_CAP_RE.match((b.get("text") or "").strip())
        if m:
            tab_caps.append({"tab_id": m.group(1), "caption": m.group(2).strip(),
                             "locator": b["locator"]})

    # ---------------- figures.json：每张原图一条，含像素信息与可读性判定
    figs = []
    used_caps = set()
    for idx, d in enumerate(images):
        cap = next((c for c in captions if d["name"].lower().find(c["fig_id"].lower()) >= 0), None)
        if cap is None and len(captions) == len(images):
            cap = captions[idx]
        if cap is not None:
            used_caps.add(id(cap))
        figs.append({
            "figure_id": f"FIG-{d['name']}",
            "file": d["rel"],
            "width_px": d["meta"].get("width"),
            "height_px": d["meta"].get("height"),
            "format": d["meta"].get("format"),
            "file_kb": d["meta"].get("file_kb"),
            "caption": cap["caption"] if cap else None,
            "caption_locator": cap["locator"] if cap else None,
            "ocr_text": core.clip(d["text"], 400) if d["text"] else None,
            "axis_type": None,
            "axis_note": "未做像素级标定：本 Skill 不臆造坐标刻度；如需数值化请在报告中按"\
                         "“无法确定”登记或提供含刻度的原图/原始数据表。",
            "readability": "image_only",
        })
    for c in captions:
        if id(c) in used_caps:
            continue
        figs.append({"figure_id": f"FIG-{c['fig_id']}", "file": None, "width_px": None,
                     "height_px": None, "caption": c["caption"], "caption_locator": c["locator"],
                     "ocr_text": None, "axis_type": None,
                     "axis_note": "仅有正文图注，未提供原图文件",
                     "readability": "caption_only"})
    core.write_json(os.path.join(out, "figures.json"),
                    {"figures": figs, "count": len(figs),
                     "rule": "每例至少登记 1 张原图；未提供像素/刻度时不生成数据点"})

    # ---------------- table_data.csv：逐格，保留表头与单位
    trows = []
    tables_meta = []
    ti = 0
    for d in docs:
        for b in d["blocks"]:
            if not b.get("rows"):
                continue
            ti += 1
            rows = b["rows"]
            header = rows[0]
            units = [head_unit(h) for h in header]
            tables_meta.append({"table_id": f"T{ti}", "file": d["rel"], "n_rows": len(rows) - 1,
                                "n_cols": len(header), "header": header, "units": units,
                                "locator": f"{d['rel']}#T{ti}"})
            for ri, r in enumerate(rows):
                for ci, cell in enumerate(r):
                    if cell == "":
                        continue
                    trows.append([f"T{ti}", ri, ci, header[ci] if ci < len(header) else "",
                                  units[ci] if ci < len(units) else "", cell,
                                  f"{d['rel']}#T{ti}R{ri}C{ci}"])
    core.write_csv(os.path.join(out, "table_data.csv"),
                   ["table_id", "row", "col", "header", "unit", "value", "locator"], trows)

    # ---------------- chart_data.csv：把"可比较的数值列"转成序列（不做任何插值/猜测）
    crows = []
    for t in tables_meta:
        num_cols = []
        for ci, h in enumerate(t["header"]):
            vals = [r[5] for r in trows if r[0] == t["table_id"] and int(r[2]) == ci and int(r[1]) > 0]
            if vals and sum(1 for v in vals if is_number(v)) >= max(1, len(vals) * 0.8):
                num_cols.append(ci)
        if len(num_cols) < 2:
            continue
        xcol = num_cols[0]
        for ci in num_cols[1:]:
            for r in trows:
                if r[0] != t["table_id"] or int(r[2]) != ci or int(r[1]) == 0:
                    continue
                x = next((rr[5] for rr in trows
                          if rr[0] == t["table_id"] and int(rr[1]) == int(r[1]) and int(rr[2]) == xcol), "")
                crows.append([f"C{t['table_id']}", t["header"][ci], t["header"][xcol], x, r[5],
                              t["units"][ci], t["locator"]])
    core.write_csv(os.path.join(out, "chart_data.csv"),
                   ["chart_id", "series", "x_field", "x", "y", "unit", "locator"], crows)

    # ---------------- evidence.json：每条数值/结论一条证据
    ev = []
    k = 0
    for r in trows:
        if int(r[1]) == 0:
            continue
        if is_number(r[5]):
            k += 1
            ev.append({"id": f"E{k:03d}", "value": r[5], "unit": r[4] or "",
                       "field": r[3], "locator": r[6], "method": "direct_table_cell",
                       "certainty": "direct"})
    for b in blocks:
        t = (b.get("text") or "").strip()
        if not t or b.get("kind") == "table_row":
            continue
        for val, unit, raw, s, e in core.find_numbers(t):
            if not unit:
                continue
            k += 1
            ev.append({"id": f"E{k:03d}", "value": val, "unit": unit, "field": "",
                       "locator": b["locator"], "method": "text_extract",
                       "certainty": "direct", "context": core.clip(t, 120)})
    for f in figs:
        ev.append({"id": f"E{k+1:03d}" if False else "", "value": None, "unit": "",
                   "field": "figure_pixels", "locator": f.get("caption_locator") or f["file"],
                   "method": "image_meta", "certainty": "not_provided",
                   "note": f"{f['figure_id']}: 未提供可标定的像素/刻度，未生成数值"})
    ev = [x for x in ev if x["id"]]
    core.write_json(os.path.join(out, "evidence.json"),
                    {"evidence": ev, "count": len(ev),
                     "certainty_levels": {"direct": "材料中直接读出（表格单元格/带单位原文）",
                                          "inferred": "由已读数值计算得出",
                                          "not_provided": "材料未提供，只登记缺口"}})

    # ---------------- reading_report.md
    R = ["# 图表解析报告\n",
         "## 一、必做对象清点\n",
         f"- 原图文件：{len(images)} 张" + ("" if images else "（**未提供原图**，仅能依据图注行文）"),
         f"- 正文图注：{len(captions)} 条",
         f"- 原表：{len(tables_meta)} 张，合计 {sum(t['n_rows'] for t in tables_meta)} 行",
         "\n### 1.1 原图清单\n"]
    if figs:
        R += ["| 图 | 文件 | 尺寸(px) | 图注 | 可读性 |", "|---|---|---|---|---|"]
        for f in figs:
            R.append(f"| {f['figure_id']} | {f['file'] or '—'} | "
                     f"{(str(f['width_px']) + '×' + str(f['height_px'])) if f['width_px'] else '—'} | "
                     f"{core.clip(f['caption'] or '材料未给图注', 40)} | {f['readability']} |")
    else:
        R.append("- 未提供任何图像文件：凡涉及图面数值的问题一律登记为“无法确定”。")
    R.append("\n### 1.2 原表清单\n")
    if tables_meta:
        R += ["| 表 | 文件 | 规模 | 表头（含单位） |", "|---|---|---|---|"]
        for t in tables_meta:
            heads = "；".join((h if (not u or u in h) else f"{h}({u})")
                             for h, u in zip(t["header"], t["units"]))
            R.append(f"| {t['table_id']} | {t['file']} | {t['n_rows']}×{t['n_cols']} | {core.clip(heads, 90)} |")
    else:
        R.append("- 未识别到任何表格。")

    R.append("\n## 二、可直接读出（有据）\n")
    direct = [e for e in ev if e["certainty"] == "direct"][:12]
    for e in direct:
        R.append(f"- {e['value']}{(' ' + e['unit']) if e['unit'] else ''}"
                 f"{('（' + e['field'] + '）') if e['field'] else ''} — `{e['locator']}`")
    if not direct:
        R.append("- （材料无带单位的可读数值）")

    R.append("\n## 三、合理推断（可计算，需注明算法）\n")
    inferred = []
    for t in tables_meta:
        cols = {h: i for i, h in enumerate(t["header"])}
        for ci, h in enumerate(t["header"]):
            if ci + 1 < len(t["header"]) and re.search(r"(before|after|前|后|初始|反应后)", h, re.I):
                pass
        pairs = []
        for h in t["header"]:
            for h2 in t["header"]:
                if h == h2:
                    continue
                if re.sub(r"(before|前|初始)", "", h, flags=re.I) == re.sub(r"(after|后|反应后)", "", h2, flags=re.I):
                    pairs.append((h, h2))
        for h1, h2 in pairs[:4]:
            i1, i2 = cols[h1], cols[h2]
            for r in range(1, t["n_rows"] + 1):
                a = next((x[5] for x in trows if x[0] == t["table_id"] and int(x[1]) == r and int(x[2]) == i1), "")
                b2 = next((x[5] for x in trows if x[0] == t["table_id"] and int(x[1]) == r and int(x[2]) == i2), "")
                if is_number(a) and is_number(b2) and float(a) != 0:
                    pct = (float(b2) - float(a)) / abs(float(a)) * 100
                    inferred.append(f"- {t['table_id']} 第 {r} 行：{h2} 相对 {h1} 变化 "
                                    f"{pct:+.2f}%（{a} → {b2}，`{t['locator']}R{r}`）")
    R += inferred[:10] or ["- （无成对的 before/after 列，未做推算）"]

    R.append("\n## 四、无法确定（不得当作事实）\n")
    if any(f["readability"] == "image_only" for f in figs):
        R.append("- 图面数据点：仅提供位图，无坐标刻度与标定信息，未提取任何数据点。")
    if any(f["readability"] == "caption_only" for f in figs):
        R.append("- 部分图仅有图注无原图文件，只能引用图注文字。")
    for d in docs:
        if d["status"] == "no_text_layer":
            R.append(f"- {d['rel']}：无文字层，需 OCR。")
    if not any(f["ocr_text"] for f in figs):
        R.append("- 图像文字（坐标标签、图例）：OCR 不可用或未识别出文字。")
    R.append("\n## 五、结论与取舍\n")
    R.append("- 本报告的定量结论全部来自表格单元格与带单位原文，逐条带 `locator`；")
    R.append("- 图面趋势只在图注/正文有明确表述时转写，否则不描述；")
    R.append("- 每个数值的读取路径见 `evidence.json` 的 `method` 字段（direct_table_cell / text_extract / image_meta）。")
    core.note_write(ctx, "reading_report.md", "\n".join(R))

    rl = ["# 解析与修改记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 原图登记 | figures.json | {len(figs)} 条 | 保证必做对象不漏 | 否 |",
          f"| 原表逐格 | table_data.csv | {len(trows)} 个单元格 | 可核验 | 合并单元格需确认 |",
          f"| 序列化 | chart_data.csv | {len(crows)} 个点 | 便于复算 | 否 |",
          "| 图面数值 | reading_report.md | 未标定即不提取 | 禁止构造数据点 | 是 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    extra = {"checks": {"figures": len(figs), "tables": len(tables_meta),
                        "table_cells": len(trows), "series_points": len(crows),
                        "evidence": len(ev), "images_provided": len(images)}}
    if not figs and not tables_meta:
        unc.append("材料中既无图像也无表格，不构成图表解析任务")
        core.finalize(ctx, status="cannot_determine", extra=extra)
        return
    if not images:
        unc.append("未提供原图文件，图面数值全部登记为无法确定")
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
