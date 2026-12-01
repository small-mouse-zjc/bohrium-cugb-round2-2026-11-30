#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""渲染层：SVG（零依赖、始终可用）+ PNG（PIL/ matplotlib 优先，纯标准库兜底）。

设计原则：任何渲染失败都不抛异常，只返回 False 并把原因交给调用方写进 uncertainties。
"""

import math
import os
import struct
import zlib

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/PingFang.ttc",
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "C:/Windows/Fonts/simsun.ttc",
]


def find_font():
    for p in FONT_CANDIDATES:
        if os.path.isfile(p):
            return p
    for root in ("/usr/share/fonts", "/usr/local/share/fonts", "/System/Library/Fonts"):
        if not os.path.isdir(root):
            continue
        for dirpath, _d, files in os.walk(root):
            for fn in sorted(files):
                if fn.lower().endswith((".ttf", ".ttc", ".otf")):
                    return os.path.join(dirpath, fn)
    return None


# ------------------------------------------------------------------ 纯标准库 PNG

_DIGITS = {
    "0": ((1, 1, 1), (1, 0, 1), (1, 0, 1), (1, 0, 1), (1, 1, 1)),
    "1": ((0, 1, 0), (1, 1, 0), (0, 1, 0), (0, 1, 0), (1, 1, 1)),
    "2": ((1, 1, 1), (0, 0, 1), (1, 1, 1), (1, 0, 0), (1, 1, 1)),
    "3": ((1, 1, 1), (0, 0, 1), (1, 1, 1), (0, 0, 1), (1, 1, 1)),
    "4": ((1, 0, 1), (1, 0, 1), (1, 1, 1), (0, 0, 1), (0, 0, 1)),
    "5": ((1, 1, 1), (1, 0, 0), (1, 1, 1), (0, 0, 1), (1, 1, 1)),
    "6": ((1, 1, 1), (1, 0, 0), (1, 1, 1), (1, 0, 1), (1, 1, 1)),
    "7": ((1, 1, 1), (0, 0, 1), (0, 1, 0), (0, 1, 0), (0, 1, 0)),
    "8": ((1, 1, 1), (1, 0, 1), (1, 1, 1), (1, 0, 1), (1, 1, 1)),
    "9": ((1, 1, 1), (1, 0, 1), (1, 1, 1), (0, 0, 1), (1, 1, 1)),
}


class Canvas:
    """极简 RGB 画布：矩形、线段、数字。用于无字体环境下的结构预览。"""

    def __init__(self, w, h, bg=(255, 255, 255)):
        self.w, self.h = int(w), int(h)
        self.buf = bytearray()
        row = bytes(bg) * self.w
        for _ in range(self.h):
            self.buf += row

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(c)

    def rect(self, x, y, w, h, c, fill=True, t=2):
        x, y, w, h = int(x), int(y), int(w), int(h)
        if fill:
            row = bytes(c) * max(0, w)
            for yy in range(max(0, y), min(self.h, y + h)):
                i = (yy * self.w + max(0, x)) * 3
                n = min(w, self.w - max(0, x))
                if n > 0:
                    self.buf[i:i + 3 * n] = row[:3 * n]
        else:
            for k in range(t):
                self.hline(x, x + w, y + k, c)
                self.hline(x, x + w, y + h - 1 - k, c)
                self.vline(x + k, y, y + h, c)
                self.vline(x + w - 1 - k, y, y + h, c)

    def hline(self, x0, x1, y, c):
        for x in range(int(x0), int(x1) + 1):
            self.px(x, int(y), c)

    def vline(self, x, y0, y1, c):
        for y in range(int(y0), int(y1) + 1):
            self.px(int(x), y, c)

    def line(self, x0, y0, x1, y1, c, t=2):
        x0, y0, x1, y1 = map(int, (x0, y0, x1, y1))
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.rect(x0, y0, t, t, c, fill=True)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def digits(self, x, y, s, c, scale=3):
        cx = x
        for ch in str(s):
            g = _DIGITS.get(ch)
            if g:
                for r, row in enumerate(g):
                    for k, v in enumerate(row):
                        if v:
                            self.rect(cx + k * scale, y + r * scale, scale, scale, c, fill=True)
            cx += 4 * scale

    def save(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.buf[y * stride:(y + 1) * stride]
        comp = zlib.compress(bytes(raw), 6)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", comp)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as f:
            f.write(png)
        return path


# ------------------------------------------------------------------ SVG

def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def svg_document(body, w, h, title=""):
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="Noto Sans CJK SC, Source Han Sans SC, '
        'Microsoft YaHei, WenQuanYi Zen Hei, sans-serif">\n'
        f'<title>{esc(title)}</title>\n'
        f'<rect width="{w}" height="{h}" fill="#ffffff"/>\n'
        f"{body}\n</svg>\n")


def _wrap(text, per_line):
    text = str(text or "")
    out, line = [], ""
    for ch in text:
        line += ch
        if len(line) >= per_line:
            out.append(line)
            line = ""
    if line:
        out.append(line)
    return out or [""]


def svg_mindmap(tree, path, title="思维导图", width=1400):
    """tree: {"label","children","id","evidence"}；两层横向分层布局。"""
    nodes = []

    def flatten(node, level):
        blocks = _wrap(node.get("label", ""), 16)
        h = max(1, len(blocks)) * 18 + 20
        nodes.append((node, level, blocks, h))
        for c in node.get("children") or []:
            flatten(c, level + 1)

    flatten(tree, 0)
    max_level = max(l for _n, l, _b, _h in nodes)
    col_w = max(200, int((width - 90) / max(1, max_level + 1)))
    cursor = {"y": 34.0, "max": 0.0}

    def layout(node, level):
        kids = node.get("children") or []
        h = node["_h"]
        if not kids:
            node["_y"] = cursor["y"] + h / 2
            cursor["y"] += h + 12
        else:
            ys = [layout(c, level + 1) for c in kids]
            node["_y"] = (min(ys) + max(ys)) / 2
        node["_x"] = 34 + level * col_w
        cursor["max"] = max(cursor["max"], cursor["y"])
        return node["_y"]

    for node, _l, blocks, h in nodes:
        node["_h"] = h
    layout(tree, 0)
    H = int(max(cursor["max"] + 40, 260))
    W_ = max(width, 34 + (max_level + 1) * col_w + 40)
    box_w = min(200, col_w - 16)

    parts = [f'<text x="34" y="24" font-size="17" font-weight="700" fill="#111827">{esc(title)}</text>']
    pal = ["#1d4ed8", "#0f766e", "#b45309", "#7c3aed", "#be123c", "#0369a1", "#4d7c0f"]

    def draw_edges(node):
        for c in node.get("children") or []:
            x0 = node["_x"] + box_w
            y0, y1 = node["_y"], c["_y"]
            x1 = c["_x"]
            mx = (x0 + x1) / 2
            parts.append(f'<path d="M{x0},{y0:.1f} C{mx},{y0:.1f} {mx},{y1:.1f} {x1},{y1:.1f}" '
                         f'fill="none" stroke="#9ca3af" stroke-width="1.4"/>')
            draw_edges(c)

    def draw_nodes(node, level):
        x = node["_x"]
        h = node["_h"]
        yv = node["_y"] - h / 2
        col = pal[min(level, len(pal) - 1)]
        fill = "#eff6ff" if level == 0 else ("#f8fafc" if level % 2 == 0 else "#ffffff")
        parts.append(f'<rect x="{x}" y="{yv:.1f}" width="{box_w}" height="{h}" rx="7" '
                     f'fill="{fill}" stroke="{col}" stroke-width="{2 if level == 0 else 1.2}"/>')
        for i, b in enumerate(_wrap(node.get("label", ""), 16)):
            parts.append(f'<text x="{x + 8}" y="{yv + 22 + i * 18}" font-size="13" fill="#111827">'
                         f'{esc(b)}</text>')
        nid = node.get("id")
        if nid:
            parts.append(f'<text x="{x + 8}" y="{yv + h - 5}" font-size="9" fill="#6b7280">{esc(nid)}</text>')
        for c in node.get("children") or []:
            draw_nodes(c, level + 1)

    draw_edges(tree)
    draw_nodes(tree, 0)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg_document("\n".join(parts), W_, H, title))
    return path


# ------------------------------------------------------------------ PNG 渲染链

def _flatten(tree):
    out = []

    def walk(node, level):
        out.append((node.get("id", ""), node.get("label", ""), level))
        for c in node.get("children") or []:
            walk(c, level + 1)

    walk(tree, 0)
    return out


def render_mindmap_png(tree, path, title="思维导图"):
    """返回 (ok, engine, note)。依次尝试 PIL -> matplotlib -> 纯标准库骨架图。"""
    nodes = _flatten(tree)
    try:
        from PIL import Image, ImageDraw, ImageFont
        font_path = find_font()
        W_, H_ = 1400, max(300, 60 + 46 * len(nodes))
        img = Image.new("RGB", (W_, H_), (255, 255, 255))
        dr = ImageDraw.Draw(img)
        try:
            f_title = ImageFont.truetype(font_path, 22) if font_path else ImageFont.load_default()
            f_node = ImageFont.truetype(font_path, 16) if font_path else ImageFont.load_default()
            f_id = ImageFont.truetype(font_path, 11) if font_path else ImageFont.load_default()
        except Exception:
            f_title = f_node = f_id = ImageFont.load_default()
        dr.text((30, 18), title, fill=(17, 24, 39), font=f_title)
        y = 70
        pal = [(29, 78, 216), (15, 118, 110), (180, 83, 9), (124, 58, 237), (190, 18, 60)]
        for nid, label, level in nodes:
            x = 30 + level * 62
            col = pal[min(level, len(pal) - 1)]
            dr.rectangle([x, y, x + 1320 - level * 62, y + 34], outline=col, width=2,
                         fill=(239, 246, 255) if level == 0 else "white")
            t = str(label or "")
            while f_node.getlength(t) > 1180 and len(t) > 4:
                t = t[:-2]
            dr.text((x + 10, y + 9), f"{nid} " + t, fill=(17, 24, 39), font=f_node)
            y += 46
        img.save(path, "PNG")
        return True, "PIL", ""
    except Exception as e:
        pil_note = f"PIL 渲染失败({type(e).__name__})"
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig_h = max(3.0, 0.42 * len(nodes) + 1.2)
        fig, ax = plt.subplots(figsize=(13, fig_h))
        ax.set_axis_off()
        ax.set_xlim(0, 10)
        ax.set_ylim(0, len(nodes) + 1)
        for i, (nid, label, level) in enumerate(nodes):
            yy = len(nodes) - i
            ax.add_patch(plt.Rectangle((0.2 + level * 0.55, yy - 0.34), 8.0 - level * 0.55, 0.7,
                                       fill=False, edgecolor="#1d4ed8"))
            ax.text(0.3 + level * 0.55, yy, f"{nid} {label}"[:60], fontsize=9, va="center")
        ax.set_title(title, fontsize=13)
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        return True, "matplotlib", ""
    except Exception as e:
        mpl_note = f"matplotlib 渲染失败({type(e).__name__})"
    try:
        cv = Canvas(1400, max(280, 52 * len(nodes) + 80), (255, 255, 255))
        cv.rect(0, 0, 1399, 46, (29, 78, 216), fill=True)
        y = 70
        cols = [(29, 78, 216), (15, 118, 110), (180, 83, 9), (124, 58, 237), (190, 18, 60)]
        for nid, _label, level in nodes:
            x = 30 + level * 70
            cv.rect(x, y, 1300 - level * 70, 34, cols[min(level, len(cols) - 1)], fill=False, t=2)
            cv.digits(x + 12, y + 10, "".join(ch for ch in str(nid) if ch.isdigit()) or "0",
                      (17, 24, 39), scale=3)
            y += 52
        cv.save(path)
        return True, "stdlib-skeleton", f"{pil_note}; {mpl_note}; 无 CJK 字体，PNG 为结构骨架（编号对应 mindmap.json 的节点 id），文字以 mindmap.mmd/.svg 为准"
    except Exception as e:
        return False, "none", f"全部渲染器失败: {type(e).__name__}"


def write_svg_bar_chart(path, rows, title="数据概览", xlabel="", ylabel=""):
    """rows: [(label, value)]；零依赖 SVG 柱状图。"""
    rows = [(str(a), float(b)) for a, b in rows if isinstance(b, (int, float))]
    if not rows:
        return None
    W_, H_ = 900, 420
    mx = max(v for _l, v in rows) or 1.0
    bw = (W_ - 140) / max(1, len(rows))
    parts = [f'<text x="50" y="30" font-size="18" font-weight="700" fill="#111827">{esc(title)}</text>',
             f'<line x1="60" y1="360" x2="{W_-40}" y2="360" stroke="#374151" stroke-width="1.5"/>',
             f'<line x1="60" y1="60" x2="60" y2="360" stroke="#374151" stroke-width="1.5"/>']
    for i, (lab, v) in enumerate(rows):
        h = (v / mx) * 280
        x = 70 + i * bw
        parts.append(f'<rect x="{x:.0f}" y="{360-h:.0f}" width="{bw*0.62:.0f}" height="{h:.0f}" '
                     f'fill="#2563eb" opacity="0.85"/>')
        parts.append(f'<text x="{x:.0f}" y="{352-h:.0f}" font-size="11" fill="#111827">{esc(v)}</text>')
        parts.append(f'<text x="{x:.0f}" y="378" font-size="10" fill="#374151">{esc(lab[:12])}</text>')
    parts.append(f'<text x="{W_-90}" y="395" font-size="11" fill="#6b7280">{esc(xlabel)}</text>')
    parts.append(f'<text x="10" y="70" font-size="11" fill="#6b7280">{esc(ylabel)}</text>')
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg_document("\n".join(parts), W_, H_, title))
    return path
