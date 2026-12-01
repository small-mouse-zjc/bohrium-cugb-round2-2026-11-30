#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阅读01 文献文档解析：把 PDF/DOCX 拆成可定位、且**按阅读顺序排列**的文档树与块流。

与上一版的差别（全部对应题面"提得全 / 排得对 / 拆得清 / 核得回"）：
  排得对 —— 新增 scripts/layout.py：pymupdf 坐标级栏检测 + 全文整宽元素分段，
            双栏页按"左栏整列 → 右栏整列"重排；无坐标时退回 -layout 空隙启发式；
  提得全 —— 页眉/页脚/页码按"顶端底端位置 + 跨页重复"双判据剔除，单独留档不混进正文；
  拆得清 —— 表格按单元格展开（合并单元格向右填充）、脚注/公式/参考文献单独成类；
  核得回 —— locator 永远写原始页码与原始行锚点，重排只改 order，不改定位。

产物：doc.json / blocks.jsonl / parse_report.md / revision_log.md
      / material_index.csv / equations.csv / references.csv / result.json
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core
import layout

HEAD_RE = re.compile(r"^(?:(第[一二三四五六七八九十]+[章节])|(\d+(?:\.\d+)*)[\s\.、])\s*(\S.{0,60})$")

# layout 已经定好类型的块，不再走标题判定
FIXED = {"running_head", "running_foot", "footnote", "formula", "reference",
         "reference_head", "table_row"}


def classify(text, style=""):
    t = (text or "").strip()
    if not t:
        return None
    st = (style or "").lower()
    if "heading" in st or "标题" in st:
        lvl = 1
        m = re.search(r"(\d+)", st)
        if m:
            lvl = min(6, max(1, int(m.group(1))))
        return ("heading", lvl)
    m = HEAD_RE.match(t)
    if m and len(t) <= 60:
        num = m.group(2) or ""
        lvl = num.count(".") + 1 if num else 1
        return ("heading", min(6, lvl))
    if re.match(r"^图\s*\d+|^Fig(?:ure)?\.?\s*\d+", t) and len(t) <= 200:
        return ("figure_caption", 0)
    if re.match(r"^表\s*\d+|^Table\s*\d+", t) and len(t) <= 200:
        return ("table_caption", 0)
    if t.startswith(("摘要", "Abstract", "关键词", "Keywords")):
        return ("front_matter", 0)
    return ("paragraph", 0)


def type_of(b):
    """类型判定的优先级：版面层定死的 > 标题 > 公式 > 脚注 > 图注/表注 > 段落。

    标题必须排在脚注前面：编号开头的行在页首是"2 Methods"，在页脚才是脚注，
    全靠 layout 给的 y_ratio 区分。
    """
    k = b.get("kind")
    if k in FIXED:
        return k, 0
    info = classify(b.get("text"), b.get("style")) or ("paragraph", 0)
    if info[0] != "paragraph":
        return info
    if b.get("is_formula"):
        return ("formula", 0)
    if b.get("is_footnote"):
        return ("footnote", 0)
    return ("paragraph", 0)


def collect(docs):
    """把每份材料变成统一块流，并记录版面统计。"""
    blocks, lay = [], {}
    for d in docs:
        if d.get("kind") == "pdf":
            bl, info = layout.build(d)
            lay[d["rel"]] = info
            blocks.extend(bl)
            continue
        # 非 PDF：沿用底座的原生结构化块（docx 段落样式 / xlsx 行 / pptx 页）
        for b in core.build_blocks([d]):
            nb = dict(b)
            nb.setdefault("kind", "para")
            nb.setdefault("zone", "body")
            nb.setdefault("page", None)
            nb.setdefault("col", 0)
            blocks.append(nb)
        lay[d["rel"]] = {"mode": "native-%s" % d.get("kind"), "pages": 0,
                         "two_column_pages": 0, "running_head": 0, "running_foot": 0,
                         "footnote": 0, "formula": 0, "reference": 0,
                         "tables": 0, "table_rows": 0, "notes": []}
    for i, b in enumerate(blocks, 1):
        b["order"] = i
    return blocks, lay


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "阅读01")
    out, unc = ctx["out"], ctx["unc"]
    docs = ctx["docs"]

    blocks, lay = collect(docs)

    # ---------- blocks.jsonl：一行一块，带阅读顺序、类型、层级、定位
    lines, sec_path = [], []
    per_doc = {}
    for b in blocks:
        kind, level = type_of(b)
        if kind == "heading":
            sec_path = sec_path[: max(0, level - 1)] + [b["text"][:40]]
        per_doc.setdefault(b["doc"], {})
        per_doc[b["doc"]][kind] = per_doc[b["doc"]].get(kind, 0) + 1
        lines.append({"id": b.get("bid") or "%s-B%s" % (b["doc"][:6], b["order"]),
                      "order": b["order"], "doc": b["doc"], "type": kind, "level": level,
                      "text": b["text"], "locator": b["locator"],
                      "page": b.get("page"), "col": b.get("col"), "zone": b.get("zone", "body"),
                      "section": " / ".join(sec_path) if sec_path and kind != "heading" else "",
                      "chars": len(b.get("text") or "")})
    core.note_write(ctx, "blocks.jsonl",
                    "\n".join(json.dumps(r, ensure_ascii=False) for r in lines))

    # ---------- 结构元素：公式编号对照 / 参考文献 / 脚注
    eqs = layout.equations_of(blocks)
    refs = layout.references_of(blocks)
    fns = [b for b in blocks if b.get("kind") == "footnote"]
    heads = [b for b in blocks if b.get("kind") in ("running_head", "running_foot")]

    eq_rows = [[e["number"], e["text"], e["locator"], e["order"], e["greek"] or ""] for e in eqs]
    core.write_csv(os.path.join(out, "equations.csv"),
                   ["number", "text", "locator", "order", "greek"], eq_rows)

    ref_rows = [[i, b["text"], b["locator"]] for i, b in enumerate(refs, 1)]
    core.write_csv(os.path.join(out, "references.csv"), ["index", "text", "locator"], ref_rows)

    # ---------- doc.json：文档树（重排后的阅读顺序 + 原始定位）
    doc_tree = {"documents": [], "generated_from": [d["rel"] for d in docs],
                "reading_order": "column-major per page; locator keeps original page/line"}
    for d in docs:
        node = {"file": d["rel"], "kind": d["kind"], "bytes": d["bytes"],
                "sha256_16": d["sha256"], "extractor": d["extractor"], "status": d["status"],
                "chars": d["chars"], "meta": d.get("meta", {}), "sections": [],
                "tables": [], "figures": [], "footnotes": [], "warnings": d["warnings"],
                "layout": lay.get(d["rel"], {})}
        sub = [b for b in blocks if b["doc"] == d["rel"]]
        node["block_count"] = len(sub)
        cur = None
        for b in sub:
            kind, level = type_of(b)
            if kind == "heading":
                cur = {"title": b["text"], "level": level, "locator": b["locator"],
                       "paragraphs": []}
                node["sections"].append(cur)
            elif kind == "figure_caption":
                node["figures"].append({"caption": b["text"], "locator": b["locator"]})
            elif kind == "table_caption":
                node["tables"].append({"caption": b["text"], "locator": b["locator"]})
            elif kind == "table_row":
                node["tables"].append({"row": b["text"], "locator": b["locator"]})
            elif kind == "footnote":
                node["footnotes"].append({"text": core.clip(b["text"], 300),
                                          "locator": b["locator"]})
            elif kind in ("running_head", "running_foot", "formula", "reference",
                          "reference_head"):
                continue
            elif cur is not None and b.get("text"):
                cur["paragraphs"].append({"text": core.clip(b["text"], 400),
                                          "locator": b["locator"]})
            elif b.get("text"):
                node["sections"].append({"title": "（文首未分节）", "level": 1,
                                         "locator": b["locator"], "paragraphs":
                                         [{"text": core.clip(b["text"], 400),
                                           "locator": b["locator"]}]})
        node["equations"] = [{"number": e["number"], "text": core.clip(e["text"], 300),
                              "locator": e["locator"]} for e in eqs if e["locator"].startswith(d["rel"] + "#")]
        node["references"] = [{"text": core.clip(b["text"], 300), "locator": b["locator"]}
                              for b in refs if b["doc"] == d["rel"]]
        doc_tree["documents"].append(node)
    core.write_json(os.path.join(out, "doc.json"), doc_tree)

    # ---------- parse_report.md
    total_blocks = len(lines)
    types = {}
    for r in lines:
        types[r["type"]] = types.get(r["type"], 0) + 1
    total_chars = sum(d["chars"] for d in docs)
    pages = sum(v.get("pages", 0) for v in lay.values())
    two_col = sum(v.get("two_column_pages", 0) for v in lay.values())
    R = ["# 文档解析报告\n", "## 一、总览\n",
         f"- 输入文件：{len(docs)} 个；可解析：{ctx['health']['usable']} 个；异常：{ctx['health']['problem']} 个",
         f"- 抽取文本总量：{total_chars} 字符；块数：{total_blocks}" + (f"；PDF 页数：{pages}" if pages else ""),
         f"- 章节数：{sum(len(n['sections']) for n in doc_tree['documents'])}；"
         f"表/表行：{sum(len(n['tables']) for n in doc_tree['documents'])}；"
         f"图注：{sum(len(n['figures']) for n in doc_tree['documents'])}",
         f"- 双栏页：{two_col} 页；页眉页脚剔除：{len(heads)} 行；脚注：{len(fns)} 段；"
         f"公式：{len(eqs)} 条；参考文献：{len(refs)} 条",
         "\n## 二、版面还原（逐文件）\n",
         "| 文件 | 版面模式 | 页 | 双栏页 | 页眉/页脚 | 脚注 | 公式 | 参考 | 表/行 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for rel, info in lay.items():
        cnt = per_doc.get(rel, {})
        R.append("| %s | %s | %s | %s | %s/%s | %s | %s | %s | %s/%s |" % (
            rel, info.get("mode"), info.get("pages") or "—", info.get("two_column_pages"),
            cnt.get("running_head", 0), cnt.get("running_foot", 0),
            cnt.get("footnote", 0), cnt.get("formula", 0),
            cnt.get("reference", 0) + cnt.get("reference_head", 0),
            info.get("tables", 0), cnt.get("table_row", 0)))
    R.append("\n阅读顺序规则：同页内以「跨栏整宽元素」（标题、通栏图表）分段，段内按"
             "「左栏整列 → 右栏整列」输出；`blocks.jsonl` 的 `order` 是阅读顺序，"
             "`locator` 保留原始页与原始行锚点，重排可被反查。\n")

    R.append("\n## 三、逐文件抽取状态\n")
    R += ["| 文件 | 类型 | 抽取器 | 字符 | 块 | 状态 | 告警 |", "|---|---|---|---|---|---|---|"]
    for d in docs:
        nb = sum(1 for b in blocks if b["doc"] == d["rel"])
        R.append(f"| {d['rel']} | {d['kind']} | {d['extractor']} | {d['chars']} | {nb} | "
                 f"{d['status']} | {'; '.join(d['warnings'])[:80] or '—'} |")

    R.append("\n## 四、块类型分布\n")
    for k, v in sorted(types.items(), key=lambda kv: -kv[1]):
        R.append(f"- {k}: {v}")

    R.append("\n## 五、章节骨架\n")
    for n in doc_tree["documents"]:
        R.append(f"### {n['file']}")
        if not n["sections"]:
            R.append("- （未识别到标题层级，全部作为段落处理）")
        for s in n["sections"][:40]:
            R.append(f"- {'  ' * max(0, s['level'] - 1)}{s['title']}  `{s['locator']}`"
                     f"（{len(s['paragraphs'])} 段）")
        R.append("")

    R.append("\n## 六、公式编号对照\n")
    if eqs:
        for e in eqs[:30]:
            R.append(f"- ({e['number']}) `{e['locator']}` {core.clip(e['text'], 160)}")
    else:
        R.append("- 未识别到公式行；若材料含公式却未识别，多为公式被转成图片或符号字体缺字，需人工确认。")

    R.append("\n## 七、参考文献（%d 条）\n" % len(refs))
    for b in refs[:20]:
        R.append(f"- `{b['locator']}` {core.clip(b['text'], 160)}")
    if not refs:
        R.append("- 未识别到参考文献条目。")

    R.append("\n## 八、页面边框区留档（页眉/页脚/页码，已排除出正文）\n")
    if heads:
        for b in heads[:20]:
            R.append(f"- [{b.get('kind')}] `{b['locator']}` {core.clip(b['text'], 120)}")
    else:
        R.append("- 未检出跨页重复的页眉/页脚/页码。")

    R.append("\n## 九、缺口与不确定\n")
    gaps = []
    for rel, info in lay.items():
        if info.get("mode") == "layout-text":
            gaps.append(f"- {rel}：只能按 `-layout` 文本空隙估计栏位，栏序修正为启发式，多栏复杂版面需人工复核。")
        if info.get("mode") == "text_lines":
            gaps.append(f"- {rel}：抽取结果无坐标信息，栏序修正未启用（已在 result.json 声明）。")
    for d in docs:
        if d["status"] == "no_text_layer":
            gaps.append(f"- {d['rel']}：无文字层，需 OCR；本次未对图像内容作任何推断。")
        if d["status"] == "unsupported":
            gaps.append(f"- {d['rel']}：格式未支持（{d['ext']}），仅登记元数据。")
        if d["chars"] == 0 and d["kind"] != "image":
            gaps.append(f"- {d['rel']}：抽出 0 字符，判定为不可用。")
    if not any(n["tables"] for n in doc_tree["documents"]):
        gaps.append("- 未识别到表格：若材料含表，可能为图片化表格或行列粘连，需人工确认。")
    R += gaps or ["- （无）"]

    R.append("\n## 十、复核路径\n")
    R.append("1. `blocks.jsonl` 每行一个块：`order` 是阅读顺序，`locator` 是原文位置；")
    R.append("2. `doc.json` 给出章节—段落—表格三级树，并附 `layout` 版面统计与 `equations`/`references`；")
    R.append("3. 打开原文对应页（`locator` 的 `p`）核对该行文本；若行序与阅读顺序不符，按 `order` 重排即可复现；")
    R.append("4. `equations.csv`、`references.csv` 是公式与文献的独立对照表，可单独流转。")
    core.note_write(ctx, "parse_report.md", "\n".join(R))

    rl = ["# 解析与修改记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 文本抽取 | blocks.jsonl | 生成 {total_blocks} 块 | 提供可定位最小单元 | 否 |",
          f"| 栏序还原 | blocks.jsonl `order` | 重排 {two_col} 个双栏页 | 避免串栏、错行 | 复杂三栏需确认 |",
          f"| 页眉页脚 | parse_report.md 第八节 | 剔除 {len(heads)} 行 | 防止页眉混进正文 | 否 |",
          f"| 公式 | equations.csv | 识别 {len(eqs)} 条并给出编号对照 | 符号保真与可引用 | 缺字公式需确认 |",
          f"| 参考文献 | references.csv | 识别 {len(refs)} 条 | 文献表可独立复用 | 否 |",
          f"| 结构识别 | doc.json | 识别 {sum(len(n['sections']) for n in doc_tree['documents'])} 个章节标题 | 层级重建 | 标题样式不规范处需确认 |",
          "| 表格 | doc.json | 按单元格展开为 table_row，合并单元格向右填充 | 保证单元格归属可定位 | 跨页续表需确认 |",
          "| 无文字层 | parse_report.md | 不构造内容，仅记缺口 | 禁止凭空补写 | 是 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    # ---------- 收口
    for rel, info in lay.items():
        if info.get("mode") in ("text_lines",):
            unc.append(f"{rel} 无坐标信息，栏序修正未启用；块定位仍逐行可回溯")
    extra = {"checks": {"blocks": total_blocks, "chars": total_chars,
                        "documents": len(docs), "usable": ctx["health"]["usable"],
                        "sections": sum(len(n["sections"]) for n in doc_tree["documents"]),
                        "tables": sum(len(n["tables"]) for n in doc_tree["documents"]),
                        "two_column_pages": two_col,
                        "running_headers_removed": len(heads),
                        "footnotes": len(fns), "equations": len(eqs),
                        "references": len(refs),
                        "order_is_monotonic": all(
                            lines[i]["order"] < lines[i + 1]["order"] for i in range(len(lines) - 1))}}
    if total_blocks == 0:
        unc.append("未抽出任何块，文档树为空")
        core.finalize(ctx, status="cannot_determine", extra=extra)
        return
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
