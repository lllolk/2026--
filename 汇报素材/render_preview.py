# -*- coding: utf-8 -*-
"""Approximate slide renderer for layout QA (PIL based)."""
import io
import os
from pptx import Presentation
from pptx.util import Emu
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PPTX = os.path.join(ROOT, "CAMPrints 相机指纹识别系统 · 复现与融合改进实验展示.pptx")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_preview")
os.makedirs(OUT, exist_ok=True)

SCALE = 144.0  # px per inch
EMU_IN = 914400.0

FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"
if not os.path.exists(FONT_BOLD):
    FONT_BOLD = FONT_REG

_font_cache = {}


def font(size_pt, bold=False):
    key = (round(size_pt * 2) / 2, bold)
    if key not in _font_cache:
        px = int(round(size_pt * SCALE / 72.0))
        _font_cache[key] = ImageFont.truetype(FONT_BOLD if bold else FONT_REG, px, index=0)
    return _font_cache[key]


def px(v):
    return int(round(Emu(v).inches * SCALE))


def color_of(fmt, default=None):
    try:
        if fmt.type is not None and fmt.type == 1:  # solid
            c = fmt.fore_color.rgb
            return (c[0], c[1], c[2])
    except Exception:
        pass
    return default


def shape_fill_color(shape):
    try:
        if shape.fill.type == 1:
            c = shape.fill.fore_color.rgb
            return (c[0], c[1], c[2])
    except Exception:
        pass
    return None


def shape_line(shape):
    try:
        if shape.line.fill.type == 1:
            c = shape.line.color.rgb
            w = shape.line.width.pt if shape.line.width else 0.75
            return (c[0], c[1], c[2]), max(1, int(round(w)))
    except Exception:
        pass
    return None, 0


def wrap_text(draw, text, fnt, max_w):
    lines = []
    for raw in text.split("\n"):
        if raw == "":
            lines.append("")
            continue
        cur = ""
        for ch in raw:
            test = cur + ch
            if draw.textlength(test, font=fnt) <= max_w or not cur:
                cur = test
            else:
                # try to break at last space
                idx = cur.rfind(" ")
                if idx > len(cur) * 0.5:
                    lines.append(cur[:idx])
                    cur = cur[idx + 1:] + ch
                else:
                    lines.append(cur)
                    cur = ch
        if cur != "":
            lines.append(cur)
    return lines


def draw_text_frame(draw, shape, box):
    tf = shape.text_frame
    if not tf or not tf.text.strip():
        return
    x0, y0, x1, y1 = box
    ml = px(tf.margin_left or 0)
    mr = px(tf.margin_right or 0)
    mt = px(tf.margin_top or 0)
    mb = px(tf.margin_bottom or 0)
    max_w = max(10, (x1 - x0) - ml - mr)
    # collect lines per paragraph with runs
    rendered = []  # (segments, align, line_spacing)
    for p in tf.paragraphs:
        segs = []
        for r in p.runs:
            if not r.text:
                continue
            size = r.font.size.pt if r.font.size else 14
            bold = bool(r.font.bold)
            col = (28, 39, 51)
            try:
                if r.font.color and r.font.color.rgb is not None:
                    c = r.font.color.rgb
                    col = (c[0], c[1], c[2])
            except Exception:
                pass
            segs.append((r.text, size, bold, col))
        if not segs:
            rendered.append(([], p.alignment, p.line_spacing or 1.0))
            continue
        rendered.append((segs, p.alignment, p.line_spacing or 1.0))

    # first pass: break into visual lines, keeping segment styling roughly
    vis = []  # (text, font, color, align, line_h)
    for segs, align, ls in rendered:
        if not segs:
            vis.append(("", font(10), (0, 0, 0), align, int(10 * 1.2)))
            continue
        # merge segments into one string but remember per-char style is hard; use first seg font for measure and split by chars
        merged = "".join(s[0] for s in segs)
        fnt = font(segs[0][1], segs[0][2])
        col = segs[0][3]
        for s in segs[1:]:
            if s[1] != segs[0][1] or s[2] != segs[0][2]:
                pass
        lines = wrap_text(draw, merged, fnt, max_w)
        size_pt = segs[0][1]
        for ln in lines:
            vis.append((ln, fnt, col, align, int(round(size_pt * 1.2 * ls * SCALE / 72.0))))

    total_h = sum(v[4] for v in vis)
    anchor = tf.vertical_anchor
    ty = y0 + mt
    avail = (y1 - y0) - mt - mb
    if anchor == 3:  # middle
        ty = y0 + mt + max(0, (avail - total_h) / 2)
    elif anchor == 4:  # bottom
        ty = y1 - mb - total_h
    for text, fnt, col, align, lh in vis:
        tw = draw.textlength(text, font=fnt)
        if align == 2 or align == 6:  # center
            tx = x0 + ml + (max_w - tw) / 2
        elif align == 3 or align == 7:  # right
            tx = x0 + ml + (max_w - tw)
        else:
            tx = x0 + ml
        draw.text((tx, ty + lh * 0.10), text, font=fnt, fill=col)
        ty += lh


def render_autoshape(draw, shape, box):
    x0, y0, x1, y1 = box
    st = shape.shape_type
    fill = shape_fill_color(shape)
    lc, lw = shape_line(shape)
    name = shape.name.lower()
    if "chevron" in name:
        d = int((y1 - y0) * 0.28)
        pts = [(x0, y0), (x1 - d, y0), (x1, (y0 + y1) // 2), (x1 - d, y1), (x0, y1), (x0 + d, (y0 + y1) // 2)]
        if fill: draw.polygon(pts, fill=fill)
        if lc: draw.line(pts + [pts[0]], fill=lc, width=lw)
    elif "pentagon" in name or shape.name.startswith("五边形"):
        d = int((y1 - y0) * 0.28)
        pts = [(x0, y0), (x1 - d, y0), (x1, (y0 + y1) // 2), (x1 - d, y1), (x0, y1)]
        if fill: draw.polygon(pts, fill=fill)
        if lc: draw.line(pts + [pts[0]], fill=lc, width=lw)
    elif "right arrow" in name or "右箭头" in shape.name:
        ah = (y1 - y0)
        head_w = int(ah * 0.6)
        shaft_h = int(ah * 0.5)
        cy = (y0 + y1) // 2
        pts = [(x0, cy - shaft_h // 2), (x1 - head_w, cy - shaft_h // 2), (x1 - head_w, y0),
               (x1, cy), (x1 - head_w, y1), (x1 - head_w, cy + shaft_h // 2), (x0, cy + shaft_h // 2)]
        if fill: draw.polygon(pts, fill=fill)
    elif "down arrow" in name or "下箭头" in shape.name:
        aw = (x1 - x0)
        head_h = int(aw * 0.6)
        shaft_w = int(aw * 0.5)
        cx = (x0 + x1) // 2
        pts = [(cx - shaft_w // 2, y0), (cx + shaft_w // 2, y0), (cx + shaft_w // 2, y1 - head_h),
               (x1, y1 - head_h), (cx, y1), (x0, y1 - head_h), (cx - shaft_w // 2, y1 - head_h)]
        if fill: draw.polygon(pts, fill=fill)
    elif shape.shape_type == 9 and lc:  # connector
        draw.line([x0, y0, x1, y1], fill=lc, width=lw)
        return
    else:
        is_round = "rounded" in name or "圆角" in shape.name
        is_oval = "oval" in name or "椭圆" in shape.name
        if is_oval:
            draw.ellipse([x0, y0, x1, y1], fill=fill, outline=lc, width=lw if lc else 0)
        elif is_round:
            try:
                adj = shape.adjustments[0]
            except Exception:
                adj = 0.16667
            r = int(min(x1 - x0, y1 - y0) * adj)
            draw.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill,
                                   outline=lc, width=lw if lc else 0)
        else:
            draw.rectangle([x0, y0, x1, y1], fill=fill, outline=lc, width=lw if lc else 0)
    draw_text_frame(draw, shape, box)


def render_picture(im, shape, box):
    try:
        blob = shape.image.blob
        src = Image.open(io.BytesIO(blob)).convert("RGB")
    except Exception:
        return
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    cl, ct, cr, cb = shape.crop_left, shape.crop_top, shape.crop_right, shape.crop_bottom
    sw, sh = src.size
    src = src.crop((int(cl * sw), int(ct * sh), int(sw * (1 - cr)), int(sh * (1 - cb))))
    src = src.resize((max(1, w), max(1, h)), Image.LANCZOS)
    im.paste(src, (x0, y0))


def render_table(draw, shape, box):
    table = shape.table
    x0, y0, _, _ = box
    rows = table.rows
    cols = table.columns
    ys = [y0]
    for r in rows:
        ys.append(ys[-1] + px(r.height))
    xs = [x0]
    for c in cols:
        xs.append(xs[-1] + px(c.width))
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            cell = table.cell(i, j)
            fill = None
            try:
                if cell.fill.type == 1:
                    cc = cell.fill.fore_color.rgb
                    fill = (cc[0], cc[1], cc[2])
            except Exception:
                pass
            draw.rectangle([xs[j], ys[i], xs[j + 1], ys[i + 1]], fill=fill,
                           outline=(225, 231, 239), width=1)
            tf = cell.text_frame
            # vertical middle
            txt = tf.text
            if not txt.strip():
                continue
            size = 10
            bold = False
            col = (28, 39, 51)
            align = 2
            for p in tf.paragraphs:
                if p.alignment is not None:
                    align = p.alignment
                for r_ in p.runs:
                    if r_.font.size: size = r_.font.size.pt
                    bold = bool(r_.font.bold)
                    try:
                        cc = r_.font.color.rgb
                        col = (cc[0], cc[1], cc[2])
                    except Exception:
                        pass
                    break
                break
            fnt = font(size, bold)
            mw = xs[j + 1] - xs[j] - int(0.12 * SCALE)
            lines = wrap_text(draw, txt, fnt, mw)
            lh = int(round(size * 1.2 * SCALE / 72.0))
            th = lh * len(lines)
            ty = (ys[i] + ys[i + 1]) / 2 - th / 2
            for ln in lines:
                tw = draw.textlength(ln, font=fnt)
                if align == 1:
                    tx = xs[j] + int(0.06 * SCALE)
                elif align == 3:
                    tx = xs[j + 1] - int(0.06 * SCALE) - tw
                else:
                    tx = (xs[j] + xs[j + 1]) / 2 - tw / 2
                draw.text((tx, ty), ln, font=fnt, fill=col)
                ty += lh


prs = Presentation(PPTX)
for idx, slide in enumerate(prs.slides, start=1):
    bg = (255, 255, 255)
    try:
        if slide.background.fill.type == 1:
            c = slide.background.fill.fore_color.rgb
            bg = (c[0], c[1], c[2])
    except Exception:
        pass
    im = Image.new("RGB", (int(13.333 * SCALE), int(7.5 * SCALE)), bg)
    draw = ImageDraw.Draw(im)
    for shape in slide.shapes:
        try:
            box = (px(shape.left), px(shape.top), px(shape.left) + px(shape.width), px(shape.top) + px(shape.height))
        except Exception:
            continue
        if shape.shape_type == 13:  # picture
            render_picture(im, shape, box)
        elif getattr(shape, "has_table", False) and shape.has_table:
            render_table(draw, shape, box)
        elif shape.has_text_frame or True:
            try:
                render_autoshape(draw, shape, box)
            except Exception as e:
                pass
    im.save(os.path.join(OUT, f"slide_{idx:02d}.png"))
    print("rendered", idx)
print("done", OUT)
