#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阅读01 文献文档解析：把 PDF/DOCX 拆成可定位的文档树与块流。

产物：doc.json / blocks.jsonl / parse_report.md / revision_log.md
      / material_index.csv / result.json
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

HEAD_RE = re.compile(r"^(?:(第[一二三四五六七八九十]+[章节])|(\d+(?:\.\d+)*)[\s\.、])\s*(\S.{0,60})$")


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


def outline_of(blocks):
    """返回 [(heading_text, level, block_id)] 的章节骨架。"""
    out = []
    for b in blocks:
        info = classify(b.get("text"), b.get("style"))
        if info and info[0] == "heading":
            out.append({"title": b["text"], "level": info[1], "block": b["bid"],
                        "locator": b["locator"]})
    return out


def main():
    args = core.main_args()
    ctx = core.bootstrap(args, "阅读01")
    out, unc = ctx["out"], ctx["unc"]
    docs, blocks = ctx["docs"], ctx["blocks"]

    # ---------- blocks.jsonl：一行一块，带类型、层级、定位
    lines = []
    sec_path = []
    for b in blocks:
        info = classify(b.get("text"), b.get("style")) or ("paragraph", 0)
        kind, level = info
        if kind == "heading":
            sec_path = [x for x in sec_path if True][: max(0, level - 1)] + [b["text"][:40]]
        rec = {"id": b["bid"], "doc": b["doc"], "type": kind, "level": level,
               "text": b["text"], "locator": b["locator"],
               "section": " / ".join(sec_path) if sec_path else "",
               "chars": len(b.get("text") or "")}
        if b.get("kind") == "table_row":
            rec["type"] = "table_row"
        lines.append(rec)
    core.note_write(ctx, "blocks.jsonl", "\n".join(json.dumps(r, ensure_ascii=False) for r in lines))

    # ---------- doc.json：文档树
    doc_tree = {"documents": [], "generated_from": [d["rel"] for d in docs]}
    for d in docs:
        node = {"file": d["rel"], "kind": d["kind"], "bytes": d["bytes"],
                "sha256_16": d["sha256"], "extractor": d["extractor"], "status": d["status"],
                "chars": d["chars"], "meta": d.get("meta", {}), "sections": [],
                "tables": [], "figures": [], "warnings": d["warnings"]}
        sub = [b for b in blocks if b["doc"] == d["rel"]]
        node["block_count"] = len(sub)
        cur = None
        for b in sub:
            info = classify(b.get("text"), b.get("style")) or ("paragraph", 0)
            kind, level = info
            if kind == "heading":
                cur = {"title": b["text"], "level": level, "locator": b["locator"], "paragraphs": []}
                node["sections"].append(cur)
            elif kind == "figure_caption":
                node["figures"].append({"caption": b["text"], "locator": b["locator"]})
            elif kind == "table_caption":
                node["tables"].append({"caption": b["text"], "locator": b["locator"]})
            elif kind == "table_row":
                node["tables"].append({"row": b["text"], "locator": b["locator"]})
            elif cur is not None and b.get("text"):
                cur["paragraphs"].append({"text": core.clip(b["text"], 400), "locator": b["locator"]})
            elif b.get("text"):
                node["sections"].append({"title": "（文首未分节）", "level": 1,
                                         "locator": b["locator"], "paragraphs":
                                         [{"text": core.clip(b["text"], 400), "locator": b["locator"]}]})
        doc_tree["documents"].append(node)
    core.write_json(os.path.join(out, "doc.json"), doc_tree)

    # ---------- parse_report.md：覆盖率与缺口，逐项可核对
    total_blocks = len(lines)
    types = {}
    for r in lines:
        types[r["type"]] = types.get(r["type"], 0) + 1
    total_chars = sum(d["chars"] for d in docs)
    pages = None
    for d in docs:
        if d["kind"] == "pdf":
            pages = (pages or 0) + max(1, (d["text"] or "").count("\f") + 1)
    R = ["# 文档解析报告\n", "## 一、总览\n",
         f"- 输入文件：{len(docs)} 个；可解析：{ctx['health']['usable']} 个；异常：{ctx['health']['problem']} 个",
         f"- 抽取文本总量：{total_chars} 字符；块数：{total_blocks}" +
         (f"；PDF 页数：{pages}" if pages else ""),
         f"- 章节数：{sum(len(n['sections']) for n in doc_tree['documents'])}；"
         f"表/表行：{sum(len(n['tables']) for n in doc_tree['documents'])}；"
         f"图注：{sum(len(n['figures']) for n in doc_tree['documents'])}",
         "\n## 二、逐文件\n",
         "| 文件 | 类型 | 抽取器 | 字符 | 块 | 状态 | 告警 |", "|---|---|---|---|---|---|---|"]
    for d in docs:
        nb = sum(1 for b in blocks if b["doc"] == d["rel"])
        R.append(f"| {d['rel']} | {d['kind']} | {d['extractor']} | {d['chars']} | {nb} | "
                 f"{d['status']} | {'; '.join(d['warnings'])[:80] or '—'} |")
    R.append("\n## 三、块类型分布\n")
    for k, v in sorted(types.items(), key=lambda kv: -kv[1]):
        R.append(f"- {k}: {v}")
    R.append("\n## 四、章节骨架\n")
    for n in doc_tree["documents"]:
        R.append(f"### {n['file']}")
        if not n["sections"]:
            R.append("- （未识别到标题层级，全部作为段落处理）")
        for s in n["sections"][:40]:
            R.append(f"- {'  ' * (s['level'] - 1)}{s['title']}  `{s['locator']}`"
                     f"（{len(s['paragraphs'])} 段）")
        R.append("")
    R.append("## 五、缺口与不确定\n")
    gaps = []
    for d in docs:
        if d["status"] == "no_text_layer":
            gaps.append(f"- {d['rel']}：无文字层，需 OCR；本次未对图像内容作任何推断。")
        if d["status"] == "unsupported":
            gaps.append(f"- {d['rel']}：格式未支持（{d['ext']}），仅登记元数据。")
        if d["chars"] == 0 and d["kind"] != "image":
            gaps.append(f"- {d['rel']}：抽出 0 字符，判定为不可用。")
    if not any(d["kind"] == "pdf" for d in docs):
        gaps.append("- 输入不含 PDF：表格定位、跨页续行等 PDF 特有问题未触发。")
    if not any(n["tables"] for n in doc_tree["documents"]):
        gaps.append("- 未识别到表格：若材料含表，可能为图片化表格或行列粘连，需人工确认。")
    R += gaps or ["- （无）"]
    R.append("\n## 六、复核路径\n")
    R.append("1. `blocks.jsonl` 每行一个块，`locator` 可直接回到原文位置；")
    R.append("2. `doc.json` 给出章节—段落—表格三级树，`paragraphs[].locator` 与 blocks 对齐；")
    R.append("3. 任一块文本与原文不符，即为解析错误，按 `locator` 定位重抽。")
    core.note_write(ctx, "parse_report.md", "\n".join(R))

    rl = ["# 解析与修改记录\n", "| 项 | 位置 | 动作 | 理由 | 待人工确认 |", "|---|---|---|---|---|",
          f"| 文本抽取 | blocks.jsonl | 生成 {total_blocks} 块 | 提供可定位最小单元 | 否 |",
          f"| 结构识别 | doc.json | 识别 {sum(len(n['sections']) for n in doc_tree['documents'])} 个章节标题 | 层级重建 | 标题样式不规范处需确认 |",
          "| 表格 | doc.json | 表格按行展开为 table_row 块 | 保证单元格可定位 | 合并单元格需确认 |",
          "| 无文字层 | parse_report.md | 不构造内容，仅记缺口 | 禁止凭空补写 | 是 |"]
    core.note_write(ctx, "revision_log.md", "\n".join(rl))

    extra = {"checks": {"blocks": total_blocks, "chars": total_chars,
                        "documents": len(docs), "usable": ctx["health"]["usable"],
                        "sections": sum(len(n["sections"]) for n in doc_tree["documents"]),
                        "tables": sum(len(n["tables"]) for n in doc_tree["documents"])}}
    if total_blocks == 0:
        unc.append("未抽出任何块，文档树为空")
        core.finalize(ctx, status="cannot_determine", extra=extra)
        return
    core.finalize(ctx, status="partial" if unc else "success", extra=extra)


if __name__ == "__main__":
    main()
