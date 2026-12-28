# -*- coding: utf-8 -*-
"""Build the redesigned CAMPrints course-report deck."""
import os
from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "汇报素材")
OUTFILE = os.path.join(ROOT, "CAMPrints 相机指纹识别系统 · 复现与融合改进实验展示.pptx")

NAVY = RGBColor(0x0E, 0x2A, 0x47)
NAVY2 = RGBColor(0x16, 0x39, 0x5E)
BLUE = RGBColor(0x3B, 0x6F, 0xB6)
ORANGE = RGBColor(0xE4, 0x57, 0x2E)
GREEN = RGBColor(0x2F, 0x9E, 0x63)
AMBER = RGBColor(0xB8, 0x86, 0x2B)
RED = RGBColor(0xC0, 0x39, 0x2B)
GRAY = RGBColor(0x5B, 0x6B, 0x7C)
GRAY2 = RGBColor(0x8A, 0x94, 0xA6)
INK = RGBColor(0x1C, 0x27, 0x33)
LIGHT = RGBColor(0xF6, 0xF8, 0xFB)
LIGHT2 = RGBColor(0xEE, 0xF3, 0xF9)
BORDER = RGBColor(0xE1, 0xE7, 0xEF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PALE_ORANGE = RGBColor(0xFC, 0xEF, 0xEA)
PALE_GREEN = RGBColor(0xEC, 0xF7, 0xF1)
PALE_BLUE = RGBColor(0xEC, 0xF2, 0xFA)
PALE_GRAY = RGBColor(0xF1, 0xF3, 0xF6)

FONT = "微软雅黑"
TOTAL = 19

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def tb(slide, x, y, w, h, text, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT,
       anchor=MSO_ANCHOR.TOP, line_spacing=1.12, font=FONT, wrap=True, shrink=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = wrap
    tf.margin_left = 0
    tf.margin_right = 0
    tf.margin_top = 0
    tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    lines = text if isinstance(text, list) else [text]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if isinstance(line, list):
            parts = line
        elif isinstance(line, tuple):
            parts = [line]
        else:
            parts = [(line, {})]
        for content, opts in parts:
            r = p.add_run()
            r.text = content
            f = r.font
            f.name = opts.get("font", font)
            f.size = Pt(opts.get("size", size))
            f.bold = opts.get("bold", bold)
            f.color.rgb = opts.get("color", color)
    return box


def rect(slide, x, y, w, h, fill=LIGHT, line=BORDER, line_w=0.75, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
         radius=0.06, shadow=False):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            sp.adjustments[0] = radius
        except Exception:
            pass
    if fill is None:
        sp.fill.background()
    else:
        sp.fill.solid()
        sp.fill.fore_color.rgb = fill
    if line is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = line
        sp.line.width = Pt(line_w)
    sp.shadow.inherit = shadow
    sp.text_frame.text = ""
    return sp


def line(slide, x1, y1, x2, y2, color=BORDER, width=1.0, dash=None):
    from pptx.util import Inches as I
    conn = slide.shapes.add_connector(1, I(x1), I(y1), I(x2), I(y2))
    conn.line.color.rgb = color
    conn.line.width = Pt(width)
    if dash:
        conn.line.dash_style = dash
    return conn


def arrow_right(slide, x, y, w=0.42, h=0.30, color=GRAY2):
    sp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = color
    sp.line.fill.background()
    sp.shadow.inherit = False


def arrow_down(slide, x, y, w=0.30, h=0.36, color=GRAY2):
    sp = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = color
    sp.line.fill.background()
    sp.shadow.inherit = False


def pic(slide, name, x, y, w=None, h=None):
    path = os.path.join(ASSETS, name)
    kw = {}
    if w: kw["width"] = Inches(w)
    if h: kw["height"] = Inches(h)
    return slide.shapes.add_picture(path, Inches(x), Inches(y), **kw)


def chip(slide, x, y, w, h, text, fill=PALE_BLUE, color=NAVY, size=10, bold=False, line=None):
    sp = rect(slide, x, y, w, h, fill=fill, line=line, radius=0.5)
    tf = sp.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04); tf.margin_right = Inches(0.04)
    tf.margin_top = 0; tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = text
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = color
    return sp


def page_header(slide, kicker, title, num):
    tb(slide, 0.62, 0.36, 10.5, 0.3, kicker, size=11, color=ORANGE, bold=True)
    tb(slide, 0.60, 0.64, 12.15, 0.62, title, size=24.5, color=NAVY, bold=True)
    line(slide, 0.62, 1.38, 12.72, 1.38, color=BORDER, width=1.0)
    tb(slide, 0.62, 7.13, 8.0, 0.25, "CAMPrints 复现与融合改进 · 课程汇报", size=8.5, color=GRAY2)
    tb(slide, 11.9, 7.13, 0.85, 0.25, f"{num:02d} / {TOTAL}", size=8.5, color=GRAY2, align=PP_ALIGN.RIGHT)


def set_cell(cell, text, size=10, color=INK, bold=False, fill=None, align=PP_ALIGN.CENTER,
             anchor=MSO_ANCHOR.MIDDLE, margins=(0.06, 0.02)):
    cell.margin_left = Inches(margins[0]); cell.margin_right = Inches(margins[0])
    cell.margin_top = Inches(margins[1]); cell.margin_bottom = Inches(margins[1])
    cell.vertical_anchor = anchor
    if fill is not None:
        cell.fill.solid(); cell.fill.fore_color.rgb = fill
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    for r in list(p.runs):
        r.font.size = Pt(size)
    if not p.runs:
        r = p.add_run()
    else:
        r = p.runs[0]
    r.text = text
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color


def cell_border(cell, color="E1E7EF", width=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for edge in ["lnL", "lnR", "lnT", "lnB"]:
        for e in tcPr.findall(qn("a:" + edge)):
            tcPr.remove(e)
    for i, edge in enumerate(["lnL", "lnR", "lnT", "lnB"]):
        ln = etree.SubElement(tcPr, qn("a:" + edge))
        ln.set("w", str(width)); ln.set("cap", "flat"); ln.set("cmpd", "sng"); ln.set("algn", "ctr")
        fill = etree.SubElement(ln, qn("a:solidFill"))
        clr = etree.SubElement(fill, qn("a:srgbClr"))
        clr.set("val", color)
        tcPr.remove(ln); tcPr.insert(i, ln)


def make_table(slide, x, y, w, h, data, col_widths, header_fill=NAVY, header_color=WHITE,
               row_fill_a=WHITE, row_fill_b=LIGHT, first_col_align=PP_ALIGN.LEFT,
               font_size=10, header_size=10, row_heights=None, highlight_rows=None,
               first_col_color=None, first_col_bold=False, bold_rows=None):
    rows, cols = len(data), len(data[0])
    gshape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    table = gshape.table
    table.first_row = False
    table.horz_banding = False
    for j, cw in enumerate(col_widths):
        table.columns[j].width = Inches(cw)
    if row_heights:
        for i, rh in enumerate(row_heights):
            table.rows[i].height = Inches(rh)
    for i in range(rows):
        for j in range(cols):
            cell = table.cell(i, j)
            if i == 0:
                set_cell(cell, str(data[i][j]), size=header_size, color=header_color, bold=True, fill=header_fill)
            else:
                fill = row_fill_a if i % 2 == 1 else row_fill_b
                if highlight_rows and i in highlight_rows:
                    fill = PALE_ORANGE
                bold = bool(bold_rows and i in bold_rows)
                color = INK
                if j == 0 and first_col_color:
                    color = first_col_color
                align = first_col_align if j == 0 else PP_ALIGN.CENTER
                set_cell(cell, str(data[i][j]), size=font_size, color=color,
                         bold=bold or (j == 0 and first_col_bold), fill=fill, align=align)
            cell_border(cell)
    return table


def bullet_block(slide, x, y, w, items, size=11, gap=0.42, marker_color=ORANGE, title=None,
                 title_color=NAVY, title_size=12.5):
    cy = y
    if title:
        tb(slide, x, cy, w, 0.3, title, size=title_size, color=title_color, bold=True)
        cy += gap
    for head, body in items:
        tb(slide, x, cy, w, 0.28, head, size=size + 0.5, color=INK, bold=True)
        cy += 0.26
        tb(slide, x, cy, w, 0.5, body, size=size, color=GRAY)
        cy += 0.52
    return cy


# ============================================================
# S1 cover
# ============================================================
cover_panel = os.path.join(ASSETS, "cover_panel.jpg")
if not os.path.exists(cover_panel):
    im = Image.open(os.path.join(ASSETS, "cover_art.png")).convert("RGB")
    w, h = im.size
    target = 5.98 / 7.5
    nw = int(h * target)
    if nw <= w:
        x0 = (w - nw) // 2
        im2 = im.crop((x0, 0, x0 + nw, h))
    else:
        nh = int(w / target)
        y0 = (h - nh) // 2
        im2 = im.crop((0, y0, w, y0 + nh))
    im2 = im2.resize((1196, 1500), Image.LANCZOS)
    im2.save(cover_panel, quality=92)

s = prs.slides.add_slide(BLANK)
set_bg(s, NAVY)
s.shapes.add_picture(cover_panel, Inches(7.35), Inches(0), width=Inches(5.98), height=Inches(7.5))
rect(s, 0, 0, 0.14, 7.5, fill=ORANGE, line=None, shape=MSO_SHAPE.RECTANGLE)
tb(s, 0.85, 0.78, 6.2, 0.3, "ACM MobiSys '25 · 论文复现（课程汇报）", size=12, color=RGBColor(0xF0, 0x9A, 0x7A), bold=True)
line(s, 0.87, 2.06, 2.0, 2.06, color=ORANGE, width=2.2)
tb(s, 0.85, 2.28, 6.4, 0.9, "让照片自己「开口」", size=40, color=WHITE, bold=True)
tb(s, 0.85, 3.18, 6.3, 0.9,
   [("CAMPrints 相机指纹识别", {"size": 24, "color": WHITE, "bold": True}),
    ("复现与双分数融合改进", {"size": 24, "color": WHITE, "bold": True})], line_spacing=1.18)
tb(s, 0.87, 4.62, 6.1, 0.6,
   "系统实现 · 性能评测 · 三项改进的证据分级 · 可交互演示", size=13, color=RGBColor(0xB9, 0xC7, 0xD6))
line(s, 0.87, 5.55, 6.3, 5.55, color=RGBColor(0x2C, 0x4A, 0x6B), width=1.0)
tb(s, 0.87, 5.78, 6.2, 0.65,
   [("汇报人：____________　　指导教师：____________", {"size": 11.5, "color": RGBColor(0xB9, 0xC7, 0xD6)}),
    ("2026 年 12 月", {"size": 11.5, "color": RGBColor(0xB9, 0xC7, 0xD6)})], line_spacing=1.5)
tb(s, 0.87, 6.92, 6.2, 0.3, "基于 CAMPrints 开源实现与预训练权重 · Sun et al., MobiSys '25", size=8.5, color=RGBColor(0x7F, 0x91, 0xA6))

# ============================================================
# S2 one-page summary
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "02 · 一页看懂", "先给结论：一个改进站住了，两个没有", 2)
kpis = [
    ("0.849", "融合 M3 · Pooled AUC", "基线 0.768　+0.081", ORANGE, PALE_ORANGE),
    ("0.400", "TPR @ FPR = 1%", "基线 0.038　约 10 倍", BLUE, PALE_BLUE),
    ("1 张 > 15 张", "参考图消融", "融合 1 张 0.740 > 基线 15 张 0.735", GREEN, PALE_GREEN),
]
for i, (num, label, sub, col, bg) in enumerate(kpis):
    x = 0.62 + i * 4.12
    rect(s, x, 1.55, 3.92, 1.42, fill=bg, line=None)
    tb(s, x + 0.24, 1.68, 3.5, 0.6, num, size=27 if i < 2 else 22, color=col, bold=True)
    tb(s, x + 0.24, 2.22, 3.5, 0.26, label, size=10.5, color=NAVY, bold=True)
    tb(s, x + 0.24, 2.5, 3.55, 0.3, sub, size=9.5, color=GRAY)
tb(s, 0.62, 3.18, 6, 0.3, "汇报主线", size=11, color=GRAY2, bold=True)
chain = [("01", "问题", "盗图难核验\n相机指纹可证源"), ("02", "复现", "CAMPrints 基线\n五项方法同台"),
         ("03", "实验", "36 相机 × 13 场景\n51,948 条测试对"), ("04", "诊断", "逐场景 + 参考数消融\n找边界与弱点"),
         ("05", "交付", "融合改进 + 校准\n+ 交互演示")]
x = 0.62
for i, (n, t1, t2) in enumerate(chain):
    w = 2.33
    sp = s.shapes.add_shape(MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, Inches(x), Inches(3.5), Inches(w + (0.12 if i else 0)), Inches(1.02))
    sp.fill.solid(); sp.fill.fore_color.rgb = NAVY if i != 4 else ORANGE
    sp.line.fill.background(); sp.shadow.inherit = False
    tf = sp.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.18 if i else 0.10); tf.margin_right = Inches(0.06)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER; p.line_spacing = 1.05
    r = p.add_run(); r.text = f"{n}  {t1}"
    r.font.name = FONT; r.font.size = Pt(11.5); r.font.bold = True; r.font.color.rgb = WHITE
    p2 = tf.add_paragraph(); p2.alignment = PP_ALIGN.CENTER; p2.line_spacing = 1.0
    r2 = p2.add_run(); r2.text = t2
    r2.font.name = FONT; r2.font.size = Pt(8.3); r2.font.color.rgb = RGBColor(0xDD, 0xE6, 0xEF)
    x += w + 0.09
rect(s, 0.62, 4.85, 5.9, 1.7, fill=LIGHT, line=BORDER)
tb(s, 0.86, 4.98, 5.4, 0.3, "这轮做了什么", size=12, color=NAVY, bold=True)
tb(s, 0.86, 5.32, 5.45, 1.15,
   ["· 在统一 clean 协议上复现 5 种方法（基线 / M1 / MWDCNN / M2 / 融合）",
    "· 13 个模拟编辑场景 + 参考图 1–15 张消融，全部重新校准与评测",
    "· 保留逐样本分数、阈值、判定与案例产物，结果可追溯、可复现"],
   size=10.1, color=GRAY, line_spacing=1.45)
rect(s, 6.82, 4.85, 5.9, 1.7, fill=LIGHT, line=BORDER)
tb(s, 7.06, 4.98, 5.4, 0.3, "一句话结论", size=12, color=NAVY, bold=True)
tb(s, 7.06, 5.32, 5.45, 1.18,
   [("· 融合 M3 证据最强：总体 +0.081，低误报 TPR 提升约 10 倍", {"color": ORANGE, "bold": True}),
    "· 质量加权 M1 仅 +0.005，不足以单列为贡献",
    "· 多视角 M2 总体反低于基线，只在几何场景有局部亮点（定向使用）"],
   size=10.1, color=GRAY, line_spacing=1.45)

# ============================================================
# S3 background
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "03 · 研究背景", "照片在网上飞，相机指纹留在像素里", 3)
blocks = [
    ("问题：转发时代，图片来源难核验", "平台只看到“图”，看不到“谁拍的”；盗图、洗稿、未授权转载难以举证。"),
    ("关键：每台相机的传感器噪声独一无二", "制造公差让传感器留下固定的噪声图样（PRNU），像指纹一样印在每张照片里。"),
    ("挑战：编辑会削弱指纹，但往往抹不干净", "裁剪、缩放、压缩、调色、滤镜叠加……线索被扰动，却仍有残余。"),
    ("思路（CAMPrints）：用参考图做“来源核验”", "同一台相机的 10 张参考图 → 参考指纹；可疑图对比参考指纹 → 判断是否同源。"),
]
cy = 1.62
for head, body in blocks:
    rect(s, 0.62, cy + 0.05, 0.09, 0.58, fill=ORANGE, line=None, shape=MSO_SHAPE.RECTANGLE)
    tb(s, 0.88, cy, 5.9, 0.3, head, size=12.5, color=NAVY, bold=True)
    tb(s, 0.88, cy + 0.31, 5.9, 0.55, body, size=10.5, color=GRAY, line_spacing=1.25)
    cy += 1.13
rect(s, 7.05, 1.55, 5.65, 4.55, fill=LIGHT, line=BORDER)
pic(s, "photo_sample.jpg", 7.3, 1.8, w=3.1, h=3.1)
im = Image.open(os.path.join(ROOT, "runs/visual_demo/residual_gain10.png")).convert("RGB")
tmp = os.path.join(ASSETS, "_res_inset.jpg")
im.resize((420, 420), Image.LANCZOS).save(tmp, quality=90)
pic(s, "_res_inset.jpg", 10.52, 3.28, w=1.5)
rect(s, 10.52, 3.28, 1.5, 1.5, fill=None, line=WHITE, line_w=2.5, shape=MSO_SHAPE.RECTANGLE)
chip(s, 10.58, 3.35, 1.15, 0.28, "噪声残差 ×10", fill=RGBColor(0x1F, 0x3A, 0x57), color=WHITE, size=7.8)
tb(s, 7.3, 5.0, 5.15, 0.34, "同一台相机的参考图：天空、室内、静物……内容各异，相机相同", size=10, color=NAVY, bold=True)
tb(s, 7.3, 5.36, 5.15, 0.62, "系统识别的是“相机”，不是“内容”；右侧小图为该照片的噪声残差放大显示。", size=9.3, color=GRAY)
tb(s, 0.62, 6.55, 12.1, 0.3, "背景数字：原论文报告 36 台相机、平均 AUC 0.92（其划分与口径与本轮不同，仅作背景，不能与本轮 0.849 直接比较）。",
   size=9, color=GRAY2)

# ============================================================
# S4 reproduction object and methods
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "04 · 复现对象", "复现 CAMPrints，并把三项候选改进放进同一擂台", 4)
cards = [
    ("论文", "CAMPrints（MobiSys '25, Sun et al.）", "深度去噪 + 编码器学习相机指纹；论文评测 40+ 种编辑操作，平均 AUC 0.92。"),
    ("数据", "SOCRatES / Eurecom 子集 · clean 协议", "36 台相机；SHA256 去重、排除截断图；参考 / 校准 / 测试三段隔离。"),
    ("任务", "复现 + 并行验证三项候选改进", "同一划分、同一输入、同一指标；用校准集拟合、测试集只看最终结果。"),
]
for i, (tag, head, body) in enumerate(cards):
    x = 0.62 + i * 4.12
    rect(s, x, 1.55, 3.92, 1.5, fill=LIGHT, line=BORDER)
    chip(s, x + 0.22, 1.72, 0.66, 0.3, tag, fill=NAVY, color=WHITE, size=9.5)
    tb(s, x + 0.22, 2.12, 3.5, 0.3, head, size=11.8, color=NAVY, bold=True)
    tb(s, x + 0.22, 2.44, 3.5, 0.55, body, size=9.2, color=GRAY, line_spacing=1.22)
data = [
    ["方法", "做什么", "本轮角色"],
    ["CAMPrints 基线", "指纹与参考均值算平方距离，取负号，使“越大越同源”", "主基线"],
    ["质量加权 M1", "按参考图可用像素、纹理与特征离群度加权参考特征", "候选 · 轻量增强"],
    ["MWDCNN", "原仓库 PCE 互相关分数（现有实现原样保存）", "独立基线 · 融合输入"],
    ["多视角 M2", "中心图五个子区域跨区匹配，再汇总区域距离", "候选 · 几何专项"],
    ["融合 M3", "校准集逻辑回归组合 CAMPrints 与 MWDCNN 两路分数", "重点验证 · 主改进"],
]
make_table(s, 0.62, 3.35, 12.1, 2.6, data, [2.0, 7.6, 2.5],
           row_heights=[0.42, 0.46, 0.46, 0.46, 0.46, 0.46],
           font_size=10.2, header_size=10.5, highlight_rows=[5],
           bold_rows=[5], first_col_bold=True, first_col_color=NAVY)
tb(s, 0.62, 6.25, 12.1, 0.55,
   "统一口径：所有分数“越大越支持同源”；融合分是排序判别分，不是概率。五项方法共享同一批输入与同一套设备划分。",
   size=9.3, color=GRAY2)

# ============================================================
# S5 system pipeline
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "05 · 系统框架", "一条四段式流水线：数据划分 → 双分支打分 → 融合 → 评估", 5)
stages = [
    ("01", "数据划分", [
        ("参考集 reference", "每台 10 张，构建参考指纹"),
        ("校准集 calibration", "拟合融合器、选择阈值"),
        ("测试集 test", "只评测，不参与任何选择"),
    ], PALE_BLUE),
    ("02", "双分支打分", [
        ("CAMPrints 分支", "去噪 → 残差 → 编码器 1024 维 → 平方距离"),
        ("MWDCNN 分支", "噪声提取 → PCE 互相关分数；两路同向化"),
    ], PALE_GREEN),
    ("03", "融合判定", [
        ("标准化", "按校准集均值/方差做 z-score"),
        ("逻辑回归 + 阈值", "融合分 ≥ 1.26 → 同源；阈值取自校准集"),
    ], PALE_ORANGE),
    ("04", "评估分析", [
        ("Pooled AUC", "设备聚类 bootstrap 置信区间"),
        ("TPR @ FPR=1%", "低误报工作点"),
        ("逐场景与案例", "ΔAUC、FP/FN、ROC 回放"),
    ], PALE_GRAY),
]
x0 = 0.62
for idx, (num, name, items, bg) in enumerate(stages):
    x = x0 + idx * 3.1
    rect(s, x, 1.6, 2.8, 4.5, fill=bg, line=None)
    tb(s, x + 0.22, 1.74, 0.8, 0.42, num, size=17, color=ORANGE, bold=True)
    tb(s, x + 0.22, 2.14, 2.4, 0.32, name, size=13.5, color=NAVY, bold=True)
    two = len(items) == 2
    cy = 2.95 if two else 2.62
    for head, body in items:
        rect(s, x + 0.18, cy, 2.44, 1.25 if two else 0.92, fill=WHITE, line=BORDER, radius=0.08)
        tb(s, x + 0.31, cy + 0.1, 2.2, 0.3, head, size=10.2, color=INK, bold=True)
        tb(s, x + 0.31, cy + 0.38, 2.18, 0.8, body, size=8.6, color=GRAY, line_spacing=1.12)
        cy += 1.5 if two else 1.04
    if idx < 3:
        arrow_right(s, x + 2.83, 3.65, w=0.24, h=0.34, color=GRAY2)
rect(s, 0.62, 6.32, 5.9, 0.62, fill=PALE_ORANGE, line=None)
tb(s, 0.82, 6.42, 5.6, 0.45, [[("防泄漏：", {"bold": True, "size": 9.6, "color": ORANGE}),
                               ("融合器、标准化参数与阈值只由校准集学习，测试集不参与。", {"size": 9.6, "color": INK})]])
rect(s, 6.82, 6.32, 5.9, 0.62, fill=PALE_BLUE, line=None)
tb(s, 7.02, 6.42, 5.6, 0.45, [[("可追溯：", {"bold": True, "size": 9.6, "color": BLUE}),
                               ("逐样本保存分数、阈值、判定与产物路径，案例可回放。", {"size": 9.6, "color": INK})]])

# ============================================================
# S6 pipeline visualization
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "06 · 原理可视化", "指纹长什么样：把一张照片拆到“噪声残差”", 6)
pic(s, "pipeline.png", 0.56, 1.5, w=12.2)
rect(s, 0.62, 5.64, 5.9, 1.3, fill=LIGHT, line=BORDER)
tb(s, 0.86, 5.73, 5.4, 0.3, "为什么残差可以当“指纹”", size=11.5, color=NAVY, bold=True)
tb(s, 0.86, 6.03, 5.45, 0.85,
   ["传感器制造的微小差异 → 固定的噪声图样；去噪网络剥离画面内容 → 残差保留高频纹路；编码器把残差压成 1024 维向量，用于比距离。"],
   size=9.3, color=GRAY, line_spacing=1.28)
rect(s, 6.82, 5.64, 5.9, 1.3, fill=PALE_ORANGE, line=None)
tb(s, 7.06, 5.73, 5.4, 0.3, "边界提醒", size=11.5, color=ORANGE, bold=True)
tb(s, 7.06, 6.03, 5.45, 0.85,
   ["残差 ≠ 纯 PRNU，也混入场景纹理；它不是篡改定位热图；×10 增益只用于显示。以上产物由仓库权重在本地 CPU 上真实推理生成。"],
   size=9.3, color=GRAY, line_spacing=1.28)

# ============================================================
# S7 experiment setup
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "07 · 实验设置", "36 台相机 × 13 种编辑：一次覆盖传播链的模拟考", 7)
stats = [("36", "台真实相机"), ("13", "个模拟编辑场景"), ("51,948", "条测试对（同源/异源各半）"), ("10 张", "参考图/台 · seed 42")]
for i, (num, label) in enumerate(stats):
    x = 0.62 + i * 3.06
    rect(s, x, 1.52, 2.86, 0.92, fill=LIGHT, line=BORDER)
    tb(s, x + 0.2, 1.62, 2.5, 0.44, num, size=19, color=ORANGE if i in (0, 2) else NAVY, bold=True)
    tb(s, x + 0.21, 2.06, 2.5, 0.26, label, size=9, color=GRAY)
pic(s, "gallery.png", 0.55, 2.62, w=6.55)
tb(s, 7.35, 2.6, 5.3, 0.3, "13 个标准场景（PIL/OpenCV 模拟）", size=11.5, color=NAVY, bold=True)
scenes = ["原图", "调色", "桶形畸变", "加噪", "裁剪 0.75", "旋转+裁剪", "透视+裁剪",
          "亮度调色", "高斯模糊", "中值滤波", "JPEG Q80", "四操作组合Ⅰ", "四操作组合Ⅱ"]
for i, name in enumerate(scenes):
    col, row = i % 3, i // 3
    chip(s, 7.35 + col * 1.83, 2.96 + row * 0.40, 1.72, 0.34, name, fill=LIGHT2, color=NAVY, size=9)
tb(s, 7.35, 5.0, 5.3, 0.3, "数据划分（每台相机）", size=11.5, color=NAVY, bold=True)
split = [("参考 reference", 0.30, BLUE), ("校准 calibration", 0.30, GREEN), ("测试 test", 0.40, ORANGE)]
x = 7.35
for name, frac, col in split:
    w = 5.3 * frac
    sp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(5.32), Inches(w), Inches(0.42))
    sp.fill.solid(); sp.fill.fore_color.rgb = col; sp.line.fill.background(); sp.shadow.inherit = False
    tf = sp.text_frame; tf.margin_left = 0; tf.margin_right = 0
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = name; r.font.name = FONT; r.font.size = Pt(8.6); r.font.color.rgb = WHITE
    x += w
tb(s, 7.35, 5.86, 5.3, 0.65, "参考、校准、测试图像互不重叠；查询图不在参考图中。", size=9, color=GRAY)
tb(s, 0.62, 6.42, 12.15, 0.5,
   "注意：参考图内容各异但共享相机指纹；以上是显式 PIL/OpenCV 模拟处理，不是真实平台采样；预训练权重的训练成员未知，结论不外推到未见设备。",
   size=9, color=GRAY2)

# ============================================================
# S8 main results
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "08 · 主实验", "主实验：融合把 Pooled AUC 从 0.768 拉到 0.849", 8)
pic(s, "chart_main.png", 0.45, 1.5, w=8.15)
reads = [
    ("0.849", "融合 Pooled AUC（+0.081）", ORANGE, PALE_ORANGE),
    ("CI 不重叠", "[0.827, 0.871] vs 基线 [0.738, 0.801]", BLUE, PALE_BLUE),
    ("×10", "TPR@FPR=1%：0.038 → 0.400", GREEN, PALE_GREEN),
]
cy = 1.55
for num, label, col, bg in reads:
    rect(s, 8.85, cy, 3.87, 0.86, fill=bg, line=None)
    tb(s, 9.05, cy + 0.09, 1.55, 0.4, num, size=15.5 if len(num) > 4 else 18, color=col, bold=True)
    tb(s, 9.05, cy + 0.48, 3.5, 0.3, label, size=8.6, color=INK)
    cy += 1.0
data = [
    ["方法", "Pooled AUC", "TPR@FPR=1%", "AUC 95% CI", "读数"],
    ["CAMPrints 基线", "0.768", "0.038", "[0.738, 0.801]", "低误报点非常保守"],
    ["质量加权 M1", "0.773", "0.042", "[0.742, 0.806]", "略好，幅度有限"],
    ["MWDCNN", "0.711", "0.396", "[0.689, 0.732]", "总体弱，低误报强"],
    ["多视角 M2", "0.687", "0.048", "[0.657, 0.716]", "总体低于基线"],
    ["融合 M3", "0.849", "0.400", "[0.827, 0.871]", "总体与低误报双赢"],
]
make_table(s, 0.62, 4.42, 12.1, 1.72, data, [1.95, 1.65, 1.6, 2.3, 4.6],
           row_heights=[0.34, 0.275, 0.275, 0.275, 0.275, 0.275],
           font_size=9.4, header_size=9.6, highlight_rows=[5], bold_rows=[5],
           first_col_bold=True, first_col_color=NAVY)
tb(s, 0.62, 6.35, 12.1, 0.5,
   "区间为各方法按设备聚类 bootstrap 的边际区间，不是配对差值检验；pooled 增益必须结合下一张逐场景结果一起报告。",
   size=8.8, color=GRAY2)

# ============================================================
# S9 per-scene
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "09 · 逐场景结果", "拆开看：8/13 场景提升、7 个明确；弱点是裁剪与组合链", 9)
pic(s, "chart_scene_delta.png", 0.42, 1.5, h=4.95)
pic(s, "chart_heatmap.png", 8.35, 1.55, w=4.95)
tb(s, 8.5, 5.62, 4.65, 0.3, "读图：末列（橙线）为融合；深色 = 高分", size=8.6, color=GRAY2)
rect(s, 8.45, 5.95, 4.75, 0.88, fill=PALE_ORANGE, line=None)
tb(s, 8.63, 6.02, 4.45, 0.72,
   [[("结论：", {"size": 9.6, "bold": True, "color": ORANGE}),
     ("总体增益主要来自色彩/滤波/压缩类；裁剪→重采样这类几何编辑是共同死角，单靠分数融合补不回来。",
      {"size": 9.4, "color": INK})]], line_spacing=1.2)

# ============================================================
# S10 ROC
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "10 · 为什么会提升", "融合吃到的是“互补”：两条 ROC 各有各的强项", 10)
pic(s, "chart_roc.png", 0.45, 1.52, w=12.15)
cards = [
    ("原图场景", "两者都强；融合把低误报区继续抬高（0.978）。", PALE_BLUE, BLUE),
    ("中值滤波", "MWDCNN 明显更强（0.730 vs 0.665）；融合吸收它的排序能力（0.804）。", PALE_GREEN, GREEN),
    ("裁剪 0.75", "两者都掉到 0.5–0.7：错位问题谁都不擅长；多视角在此时反而更好（0.747 vs 0.684）。", PALE_ORANGE, ORANGE),
]
for i, (head, body, bg, col) in enumerate(cards):
    x = 0.62 + i * 4.12
    rect(s, x, 5.72, 3.92, 0.96, fill=bg, line=None)
    tb(s, x + 0.2, 5.8, 3.5, 0.26, head, size=10.2, color=col, bold=True)
    tb(s, x + 0.2, 6.06, 3.55, 0.6, body, size=8.6, color=INK, line_spacing=1.15)
tb(s, 0.62, 6.78, 12.1, 0.28, "解读：融合不是“全能”，而是在同源证据多样化时更稳；几何类需要对齐/多视角等专门手段。", size=8.8, color=GRAY2)

# ============================================================
# S11 score distribution
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "11 · 分数解读", "分数长什么样：距离有重叠，融合把同源推过阈值", 11)
pic(s, "chart_dist.png", 0.62, 1.5, w=11.9)
rect(s, 0.62, 5.72, 5.9, 0.98, fill=LIGHT, line=BORDER)
tb(s, 0.84, 5.82, 5.5, 0.75,
   [[("原始距离：", {"size": 9.8, "bold": True, "color": BLUE}),
     ("同源中位数 49、异源 127，但分布重叠大——单一阈值很难同时兼顾低误报与高检出。", {"size": 9.5, "color": INK})]],
   line_spacing=1.2)
rect(s, 6.82, 5.72, 5.9, 0.98, fill=PALE_ORANGE, line=None)
tb(s, 7.04, 5.82, 5.5, 0.75,
   [[("融合分：", {"size": 9.8, "bold": True, "color": ORANGE}),
     ("同源分数整体被推到阈值 1.26 右侧；FPR=1% 时 TPR 达 0.400。阈值来自独立校准集。", {"size": 9.5, "color": INK})]],
   line_spacing=1.2)
tb(s, 0.62, 6.82, 12.1, 0.28, "注：图为原图场景（base_0）的真实测试分布；融合分是判别分，不是概率。", size=8.8, color=GRAY2)

# ============================================================
# S12 real cases
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "12 · 真实案例", "两个真实案例：机器怎么“看”同源与异源", 12)

def case_card(x, title, badge, badge_fill, query_img, refs_img, ref_cap, stats, verdict, verdict_col, bg):
    rect(s, x, 1.5, 5.95, 4.95, fill=LIGHT, line=BORDER)
    tb(s, x + 0.25, 1.62, 3.6, 0.32, title, size=12.5, color=NAVY, bold=True)
    chip(s, x + 4.35, 1.64, 1.35, 0.3, badge, fill=badge_fill, color=WHITE, size=9)
    pic(s, query_img, x + 0.25, 2.05, w=2.0, h=2.0)
    tb(s, x + 2.4, 2.08, 3.3, 0.26, "10 张参考图（同属一台相机）", size=8.8, color=GRAY2)
    pic(s, refs_img, x + 2.4, 2.36, w=3.3)
    tb(s, x + 2.4, 3.76, 3.3, 0.4, ref_cap, size=8.4, color=GRAY, line_spacing=1.18)
    tb(s, x + 0.25, 4.18, 3.3, 0.26, "查询图（中心 512 区域）", size=8.8, color=GRAY2)
    # stats
    sx = x + 0.25
    for label, value in stats:
        rect(s, sx, 4.5, 1.78, 0.82, fill=WHITE, line=BORDER, radius=0.08)
        tb(s, sx + 0.12, 4.57, 1.55, 0.24, label, size=8.2, color=GRAY2)
        tb(s, sx + 0.12, 4.8, 1.55, 0.4, value, size=12.5, color=INK, bold=True)
        sx += 1.9
    rect(s, x + 0.25, 5.5, 5.45, 0.72, fill=bg, line=None)
    tb(s, x + 0.45, 5.6, 5.0, 0.5, verdict, size=10.2, color=verdict_col, bold=True)

case_card(0.62, "同源示例（判断正确）", "同源", GREEN, "ex_same_query.jpg", "ex_same_refs.jpg",
          "参考库 #150：内容各异（天空 / 室内 / 静物），但同属一台相机。",
          [("CAMPrints 距离", "38.6"), ("融合分", "24.7"), ("阈值", "1.26")],
          "距离远低于异源典型值，融合分 24.7 远大于 1.26 → 判定同源 √", GREEN, PALE_GREEN)
case_card(6.77, "异源示例（判断正确）", "异源", ORANGE, "ex_diff_query.jpg", "ex_diff_refs.jpg",
          "参考库 #103：白墙开关特写。查询图是蓝色椅子，来自另一台相机。",
          [("CAMPrints 距离", "500.4"), ("融合分", "−11.5"), ("阈值", "1.26")],
          "距离远超同源范围，融合分 −11.5 < 1.26 → 判定异源 √", ORANGE, PALE_ORANGE)
tb(s, 0.62, 6.6, 12.1, 0.4,
   "数据来源：主实验 test_predictions（base_0，无编辑场景）。“同源/异源”是对相机来源的判断，不涉及图片内容盗用的法律结论。",
   size=8.8, color=GRAY2)

# ============================================================
# S13 evidence grading
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "13 · 改进验证", "三项候选改进，只有一个值得押注", 13)
methods = [
    ("M1", "质量加权", "0.773", "Pooled AUC（+0.005）", "TPR 0.042（基线 0.038）",
     ["按可用像素、纹理、参考特征离群度加权", "1/3/5/10/15 张消融中始终只有小幅领先",
      "与其他方法相比缺少结构性优势"],
     "证据不足 · 保留为轻量候选", "来源：主实验 pooled / TPR；refs 3/5/10/15 子实验", GRAY2, PALE_GRAY, GRAY),
    ("M2", "多视角匹配", "0.687", "Pooled AUC（−0.081）", "几何场景局部更好：0.747 vs 0.684",
     ["把中心图切成 5 个子区域做跨区匹配", "原图/调色/压缩类被大幅拖低，pooled 反低于基线",
      "若只用于几何场景，可作为融合的补充视角"],
     "不支持全局 · 几何专项候选", "来源：主实验 13 场景；几何场景配对 CI 明确为正", AMBER, RGBColor(0xF9, 0xF3, 0xE4), AMBER),
    ("M3", "双分数融合", "0.849", "Pooled AUC（+0.081）", "TPR 0.400（基线的 10 倍）",
     ["校准集逻辑回归组合 CAMPrints 与 MWDCNN", "7 个场景明确提升；参考图 1 张即超基线 15 张",
      "权重/阈值全部来自校准集，测试集零泄漏"],
     "强证据 · 主改进", "来源：主实验 + refs 消融 + 配对 bootstrap", GREEN, PALE_GREEN, GREEN),
]
for i, (tag, name, num, sub1, sub2, bullets, verdict, src, vcol, vbg, accent) in enumerate(methods):
    x = 0.62 + i * 4.12
    rect(s, x, 1.52, 3.92, 4.75, fill=WHITE, line=BORDER)
    rect(s, x, 1.52, 3.92, 0.1, fill=accent, line=None, shape=MSO_SHAPE.RECTANGLE)
    chip(s, x + 0.24, 1.76, 0.62, 0.32, tag, fill=accent, color=WHITE, size=10.5)
    tb(s, x + 0.98, 1.78, 2.6, 0.32, name, size=13, color=NAVY, bold=True)
    tb(s, x + 0.24, 2.24, 3.4, 0.55, num, size=27, color=accent if i == 2 else NAVY, bold=True)
    tb(s, x + 0.24, 2.82, 3.4, 0.26, sub1, size=9.4, color=GRAY)
    tb(s, x + 0.24, 3.1, 3.4, 0.26, sub2, size=9.4, color=GRAY)
    line(s, x + 0.24, 3.46, x + 3.68, 3.46, color=BORDER, width=0.75)
    tb(s, x + 0.24, 3.56, 3.45, 1.15,
       ["· " + b for b in bullets], size=8.9, color=INK, line_spacing=1.3)
    tb(s, x + 0.24, 4.62, 3.45, 0.55, src, size=8.2, color=GRAY2, line_spacing=1.2)
    rect(s, x + 0.24, 5.42, 3.45, 0.6, fill=vbg, line=None)
    tb(s, x + 0.38, 5.5, 3.2, 0.45, verdict, size=9.6, color=vcol, bold=True)
rect(s, 0.62, 6.42, 12.1, 0.5, fill=LIGHT, line=None)
tb(s, 0.82, 6.5, 11.8, 0.35,
   [[("取舍：", {"bold": True, "size": 9.8, "color": NAVY}),
     ("主推融合 M3；M1 作为可选增强；M2 只在几何场景做定向尝试，不写进“全局改进”的结论。", {"size": 9.8, "color": INK})]])

# ============================================================
# S14 fusion mechanics
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "14 · 改进实现", "融合器怎么搭：两步标准化 + 逻辑回归，全程校准集隔离", 14)
# flow
rect(s, 0.62, 1.6, 2.5, 0.9, fill=PALE_BLUE, line=None)
tb(s, 0.82, 1.72, 2.1, 0.3, "CAMPrints 分数", size=10.5, color=NAVY, bold=True)
tb(s, 0.82, 2.04, 2.1, 0.35, "负平方距离", size=8.8, color=GRAY)
rect(s, 0.62, 2.85, 2.5, 0.9, fill=PALE_BLUE, line=None)
tb(s, 0.82, 2.97, 2.1, 0.3, "MWDCNN 分数", size=10.5, color=NAVY, bold=True)
tb(s, 0.82, 3.29, 2.1, 0.35, "signed-log PCE", size=8.8, color=GRAY)
arrow_right(s, 3.28, 1.92, w=0.4, h=0.26)
arrow_right(s, 3.28, 3.17, w=0.4, h=0.26)
rect(s, 3.85, 1.85, 2.3, 2.3, fill=WHITE, line=BORDER)
tb(s, 4.03, 1.98, 2.0, 0.3, "z-score 标准化", size=10.5, color=NAVY, bold=True)
tb(s, 4.03, 2.32, 1.95, 1.75,
   ["均值 / 方差来自校准集：", "μ = (−77.96, 2.07)", "σ = (52.96, 0.94)", "", "z = (s − μ) / σ"],
   size=8.6, color=GRAY, line_spacing=1.35)
arrow_right(s, 6.32, 2.85, w=0.4, h=0.26)
rect(s, 6.9, 1.85, 2.55, 2.3, fill=PALE_ORANGE, line=None)
tb(s, 7.1, 1.98, 2.2, 0.3, "逻辑回归", size=10.5, color=ORANGE, bold=True)
tb(s, 7.1, 2.32, 2.2, 1.7,
   ["score = 1.40·z1 + 3.32·z2 + 0.81", "z1 = 负平方距离，z2 = signed-log PCE", "",
    "权重由校准集拟合；", "PCE 分支权重约为 CAMPrints 的 2.4 倍"],
   size=8.6, color=INK, line_spacing=1.28)
arrow_right(s, 9.62, 2.85, w=0.4, h=0.26)
rect(s, 10.2, 1.85, 2.5, 2.3, fill=WHITE, line=BORDER)
tb(s, 10.4, 1.98, 2.15, 0.3, "阈值判定", size=10.5, color=NAVY, bold=True)
tb(s, 10.4, 2.32, 2.15, 1.7,
   ["融合分 ≥ 1.26", "→ 同源", "融合分 < 1.26", "→ 异源", "阈值取自校准集 ROC", "", "（判别分 ≠ 概率）"],
   size=8.8, color=GRAY, line_spacing=1.3)
notes = [
    ("为什么 PCE 权重占大头？", "在 clean 协议里，MWDCNN 在调色、滤波、压缩类场景的区分力更强；融合主要借它的力，CAMPrints 分支提供互补与兜底。"),
    ("防泄漏三件套", "标准化参数、回归系数、融合阈值全部由校准集学习；测试集只做最终评测，不参与任何选择。"),
    ("输出怎么解释", "融合分越大越支持同源，可排序、可比较；但它是判别分，不是“同源概率”，更不是盗图结论。"),
]
cy = 4.45
for head, body in notes:
    rect(s, 0.62, cy, 0.08, 0.52, fill=ORANGE, line=None, shape=MSO_SHAPE.RECTANGLE)
    tb(s, 0.84, cy - 0.02, 11.6, 0.28, head, size=10.6, color=NAVY, bold=True)
    tb(s, 0.84, cy + 0.27, 11.75, 0.4, body, size=9.4, color=GRAY, line_spacing=1.15)
    cy += 0.78
tb(s, 0.62, 6.82, 12.1, 0.28, "融合器参数与阈值见 runs/standard_clean_s42/calibration.json，可复核。", size=8.6, color=GRAY2)

# ============================================================
# S15 refs ablation
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "15 · 参考图消融", "参考图消融：1 张融合 > 15 张基线，但救不了几何编辑", 15)
pic(s, "chart_refs.png", 0.5, 1.52, w=8.3)
data = [
    ["参考数", "基线 AUC", "融合 AUC", "融合 TPR@1%"],
    ["1 张", "0.715", "0.740", "0.165"],
    ["3 张", "0.729", "0.774", "0.236"],
    ["5 张", "0.731", "0.785", "0.246"],
    ["10 张", "0.734", "0.791", "0.280"],
    ["15 张", "0.735", "0.796", "0.289"],
]
make_table(s, 9.0, 1.62, 3.7, 2.05, data, [0.92, 0.98, 0.94, 1.08],
           row_heights=[0.35, 0.335, 0.335, 0.335, 0.335, 0.335],
           font_size=9.2, header_size=8.8, highlight_rows=[1, 5],
           bold_rows=[1], first_col_bold=True, first_col_color=NAVY)
rect(s, 9.0, 3.95, 3.7, 2.0, fill=LIGHT, line=BORDER)
tb(s, 9.2, 4.05, 3.35, 0.3, "三个读数", size=10.5, color=NAVY, bold=True)
tb(s, 9.2, 4.38, 3.35, 1.5,
   ["· 1→15 张：融合 +0.055（0.740 → 0.796）",
    "· 增益递减：1→3 +0.034，5→10 +0.006，10→15 +0.005",
    "· 融合 1 张（0.740）已高于基线 15 张（0.735）"],
   size=8.7, color=INK, line_spacing=1.32)
tb(s, 9.0, 6.08, 3.7, 0.45, "三场景子集（原图/裁剪/四操作）", size=8.4, color=GRAY2)
tb(s, 0.62, 6.55, 12.1, 0.45,
   "单 seed 点估计，仅用于趋势比较：参考图补的是“指纹估计精度”，不是几何对齐能力。",
   size=8.8, color=GRAY2)

# ============================================================
# S16 refs per scene
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "16 · 消融分场景", "参考图越多≠越稳：增长只发生在“内容类”场景", 16)
pic(s, "chart_refs_scene.png", 0.45, 1.55, w=12.2)
rect(s, 0.62, 5.62, 12.1, 0.95, fill=PALE_ORANGE, line=None)
tb(s, 0.85, 5.72, 11.6, 0.75,
   [[("结论：", {"size": 10, "bold": True, "color": ORANGE}),
     ("参考图提升的是“参考指纹估计得更准”。原图场景持续变好，但裁剪、四操作类几乎不动甚至回落——几何错位需要对齐/多视角等专门手段，堆参考图不是解药。",
      {"size": 9.6, "color": INK})]], line_spacing=1.25)
tb(s, 0.62, 6.72, 12.1, 0.28,
   "同一协议、同一 seed 的单 seed 结果；refs_10 为独立三场景消融，不与主实验 13 场景 pooled 混用。",
   size=8.7, color=GRAY2)

# ============================================================
# S17 demo system
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "17 · 可交互演示", "现场演示：打开 localhost:8501，回放每个分数与案例", 17)
rect(s, 0.62, 1.55, 7.15, 4.75, fill=LIGHT, line=BORDER)
rect(s, 0.62, 1.55, 7.15, 0.52, fill=NAVY, line=None)
for i, c in enumerate([RGBColor(0xE4, 0x57, 0x2E), RGBColor(0xE0, 0xA8, 0x3C), RGBColor(0x6B, 0xAF, 0x6E)]):
    dot = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.82 + i * 0.22), Inches(1.72), Inches(0.13), Inches(0.13))
    dot.fill.solid(); dot.fill.fore_color.rgb = c; dot.line.fill.background(); dot.shadow.inherit = False
chip(s, 1.55, 1.64, 2.2, 0.32, "localhost:8501", fill=RGBColor(0x2C, 0x4A, 0x6B), color=WHITE, size=9)
tb(s, 3.95, 1.66, 3.6, 0.3, "CAMPrints 来源验证", size=9, color=RGBColor(0xB9, 0xC7, 0xD6))
features = [("总览", "规模与方法一览"), ("相机参考图库", "36 台 × 10 张导入"),
            ("单图来源验证", "上传→编辑→判定"), ("图像编辑实验室", "串行编辑与实时分数"),
            ("批量来源筛查", "Top-K 排序与导出"), ("实验分析中心", "ROC / 阈值 / 消融"),
            ("案例与报告", "TP/TN/FP/FN 回放"), ("验证记录导出", "JSON 可追溯")]
for i, (name, sub) in enumerate(features):
    col, row = i % 2, i // 2
    x = 0.85 + col * 3.4
    y = 2.3 + row * 0.96
    rect(s, x, y, 3.15, 0.8, fill=WHITE, line=BORDER, radius=0.09)
    tb(s, x + 0.16, y + 0.12, 2.9, 0.28, name, size=10.2, color=NAVY, bold=True)
    tb(s, x + 0.16, y + 0.43, 2.9, 0.24, sub, size=8.4, color=GRAY)
rect(s, 8.05, 1.55, 4.68, 2.3, fill=WHITE, line=BORDER)
tb(s, 8.28, 1.68, 4.3, 0.3, "现场演示路线（约 3 分钟）", size=11, color=NAVY, bold=True)
tb(s, 8.28, 2.03, 4.3, 1.35,
   ["① 总览：36 台设备、5 种方法、66 个可配置操作",
    "② 单图验证：选相机 → 上传 → 运行 → 查看分数与判定",
    "③ 实验分析中心：场景 ROC、阈值回放、参考数消融",
    "④ 案例与报告：原图/处理图/去噪/残差四联图，导出验证 JSON"],
   size=9.3, color=INK, line_spacing=1.42)
tb(s, 8.28, 3.42, 4.3, 0.3, "讲解重点：单图验证 + 实验分析中心（约 3 分钟）", size=8.6, color=GRAY2)
rect(s, 8.05, 4.05, 4.68, 2.25, fill=NAVY, line=None)
tb(s, 8.28, 4.18, 4.3, 0.3, "启动方式（仓库根目录）", size=9.5, color=RGBColor(0xB9, 0xC7, 0xD6), bold=True)
tb(s, 8.28, 4.5, 4.3, 0.4, "streamlit run demo/app.py", size=10.5, color=WHITE, font="Consolas", bold=True)
tb(s, 8.28, 4.88, 4.3, 0.65, "远程服务器经 SSH 隧道映射到本地 8501；离线时本 PPT 已固化全部关键图表。",
   size=8.6, color=RGBColor(0xB9, 0xC7, 0xD6), line_spacing=1.25)
tb(s, 8.28, 5.66, 4.3, 0.5, "演示只读：不改动实验结果与运行数据。",
   size=8.6, color=RGBColor(0xB9, 0xC7, 0xD6), line_spacing=1.25)
tb(s, 0.62, 6.48, 12.1, 0.4,
   "说明：界面为本地 Streamlit 应用（demo/app.py），数据来自主 run 与各消融 run 的 metrics / predictions；演示只读，不改实验结果。",
   size=8.8, color=GRAY2)

# ============================================================
# S18 conclusions and boundaries
# ============================================================
s = prs.slides.add_slide(BLANK)
page_header(s, "18 · 结论与边界", "可以说什么、不能说什么", 18)
rect(s, 0.62, 1.55, 5.95, 4.2, fill=PALE_GREEN, line=None)
tb(s, 0.88, 1.7, 5.4, 0.35, "本轮可以得出", size=13, color=GREEN, bold=True)
tb(s, 0.88, 2.12, 5.5, 2.1,
   ["√ 融合 M3 总体有效：0.768 → 0.849（+0.081），低误报 TPR 0.038 → 0.400",
    "√ 效果场景依赖：色彩/滤波/压缩类强，裁剪与多操作链退化",
    "√ 参考图 1→15 张相关上升，融合最明显；1 张即超基线 15 张",
    "√ M1 收益微弱、M2 pooled 反低：不作为独立贡献，M2 仅几何专项",
    "√ 融合器与阈值仅用校准集，测试集零泄漏，结果可复核"],
   size=10.2, color=INK, line_spacing=1.5)
line(s, 0.9, 4.42, 6.3, 4.42, color=RGBColor(0xCF, 0xE6, 0xD8), width=0.75)
tb(s, 0.88, 4.58, 5.5, 0.28, "最强证据", size=9.2, color=GREEN, bold=True)
tb(s, 0.88, 4.9, 5.45, 0.9, "融合 AUC 0.849（CI [0.827, 0.871]）与基线区间不重叠；7 个场景的配对 CI 明确为正，且参考图 1 张即超过基线 15 张。",
   size=9.4, color=GRAY, line_spacing=1.3)
rect(s, 6.82, 1.55, 5.95, 4.2, fill=PALE_ORANGE, line=None)
tb(s, 7.08, 1.7, 5.4, 0.35, "目前不能说", size=13, color=ORANGE, bold=True)
tb(s, 7.08, 2.12, 5.5, 2.1,
   ["× 未在真实社交平台、手机截图、跨手机环境中验证（本轮为模拟处理）",
    "× 不能声明对训练未见设备/图片的泛化（预训练权重的训练成员未知）",
    "× 不能把 pooled AUC 代表每个场景，也不能与论文 0.92 直接比较",
    "× 融合分不是概率，同源判定不构成“盗图”的法律结论",
    "× 未覆盖视频、截图翻拍、多图拼接等更复杂的传播形态"],
   size=10.2, color=INK, line_spacing=1.5)
line(s, 7.1, 4.42, 12.5, 4.42, color=RGBColor(0xF0, 0xD3, 0xC9), width=0.75)
tb(s, 7.08, 4.58, 5.5, 0.28, "最大风险", size=9.2, color=ORANGE, bold=True)
tb(s, 7.08, 4.9, 5.45, 0.9, "预训练权重的训练成员不可见，且“模拟编辑”不等于真实平台传播；外部效度仍需用真实数据补证。",
   size=9.4, color=GRAY, line_spacing=1.3)
tb(s, 0.62, 5.95, 3.0, 0.3, "本轮交付", size=11, color=GRAY2, bold=True)
deliv = ["复现与校准协议", "融合改进 + 消融数据", "图表 + 交互演示", "本汇报与讲解稿"]
for i, d in enumerate(deliv):
    chip(s, 0.62 + i * 3.06, 6.28, 2.9, 0.42, d, fill=NAVY, color=WHITE, size=9.6)
tb(s, 0.62, 6.85, 12.1, 0.25, "下一步：多 seed 重复、几何场景定向优化（对齐 / 多视角融合）、真实平台外部验证。", size=8.8, color=GRAY2)

# ============================================================
# S19 closing
# ============================================================
s = prs.slides.add_slide(BLANK)
set_bg(s, NAVY)
closing_panel = os.path.join(ASSETS, "closing_panel.jpg")
if not os.path.exists(closing_panel):
    im = Image.open(os.path.join(ASSETS, "cover_art.png")).convert("RGB")
    w, h = im.size
    nw = int(h * (3.93 / 7.5))
    x0 = (w - nw) // 2
    im.crop((x0, 0, x0 + nw, h)).resize((786, 1500), Image.LANCZOS).save(closing_panel, quality=92)
s.shapes.add_picture(closing_panel, Inches(9.4), Inches(0), width=Inches(3.93), height=Inches(7.5))
rect(s, 0, 0, 0.14, 7.5, fill=ORANGE, line=None, shape=MSO_SHAPE.RECTANGLE)
tb(s, 0.95, 2.5, 7.6, 0.35, "CAMPrints · 相机指纹复现与融合改进", size=13, color=RGBColor(0xF0, 0x9A, 0x7A), bold=True)
line(s, 0.97, 3.15, 2.4, 3.15, color=ORANGE, width=2.2)
tb(s, 0.95, 3.4, 7.8, 1.0, "谢谢，请提问", size=42, color=WHITE, bold=True)
tb(s, 0.97, 4.55, 7.6, 0.9,
   ["数据与代码：runs/standard_clean_s42 · refs_1/3/5/10/15 · demo/app.py",
    "汇报材料：19 页 PPT + 逐页讲解稿（另附）"], size=11, color=RGBColor(0xB9, 0xC7, 0xD6), line_spacing=1.5)
tb(s, 0.97, 6.85, 7.8, 0.3, "2026 年 12 月 · 课程汇报", size=9.5, color=RGBColor(0x7F, 0x91, 0xA6))

NOTES = [
    "开场（20 秒）\n· 题目：让照片自己「开口」\n· 一句话：复现 CAMPrints，并验证三项改进——最后只有一个真正站住了\n· 总时长约 15 分钟：讲解 12 + 演示 3",
    "先给结论（50 秒）\n· 0.849 / +0.081；TPR 0.038 → 0.400；融合 1 张 > 基线 15 张\n· 主线：问题 → 复现 → 实验 → 诊断 → 交付\n· 三项改进：M3 站住、M1 微弱、M2 总体反低",
    "背景（50 秒）\n· PRNU：传感器固定噪声，像指纹\n· 编辑会削弱但抹不干净\n· CAMPrints：10 张参考图 → 比指纹\n· 强调：比的是相机，不是内容；0.92 仅背景，不直接比",
    "复现对象（40 秒）\n· CAMPrints 基线 + M1 + MWDCNN + M2 + 融合 M3\n· 36 台相机、clean 协议、三段隔离\n· 所有分数统一为越大越同源",
    "系统框架（50 秒）\n· 四段：数据划分 → 双分支 → 融合 → 评估\n· 防泄漏三件套：标准化参数、回归系数、阈值都只来自校准集\n· 测试集只做最终评测",
    "原理可视化（50 秒）\n· 真实产物：原图 → 裁剪 → 去噪 → 残差×10\n· 残差 ≠ 纯 PRNU；不是篡改热图；×10 仅为显示\n· 由仓库权重本地 CPU 推理生成",
    "实验设置（50 秒）\n· 36 台 / 13 场景 / 51,948 对 / 每台 10 张 / seed 42\n· 参考、校准、测试互不重叠\n· 模拟编辑不是真实平台采样，结论不外推",
    "主结果（1 分钟）\n· 基线 0.768 → 融合 0.849；CI 不重叠\n· TPR@1%：0.038 → 0.400（约 10 倍）\n· 伏笔：MWDCNN 总体 0.711 但低误报 0.396 → 互补",
    "逐场景（1 分钟）\n· 8/13 提升，7 个 CI 明确 > 0；2 个明确退化\n· 中值 +0.139 / 调色 +0.112 / JPEG +0.110 / 模糊 +0.093\n· 裁剪 0.75 与四操作组合是死角",
    "为什么提升（40 秒）\n· 原图：融合在低误报区更高\n· 中值滤波：吸收 MWDCNN 的排序能力（0.804）\n· 裁剪：两者都弱；M2 局部更好（0.747 vs 0.684）→ 但不是全局解",
    "分数分布（30 秒，可略）\n· 原始距离重叠大，单阈值难兼顾\n· 融合分把同源推过 1.26；判别分 ≠ 概率",
    "真实案例（40 秒）\n· 同源：38.6 / 24.7 → 同源\n· 异源：500.4 / −11.5 → 异源\n· 参考图内容完全不同，仍判对：比相机不比内容",
    "三项改进（1 分钟）\n· M1 +0.005 → 证据不足\n· M2 −0.081，但几何场景 0.747 → 定向候选\n· M3 +0.081、TPR×10、7 场景明确 → 强证据、主改进",
    "融合实现（50 秒）\n· z-score（校准集 μ/σ）→ 逻辑回归 1.40/3.32 → 阈值 1.26\n· PCE 权重大：它在滤波/压缩/颜色类更强\n· 参数全部校准集拟合，测试集零参与；输出不是概率",
    "参考数消融（40 秒）\n· 融合 1→15 张 +0.055；后段递减\n· 融合 1 张 0.740 > 基线 15 张 0.735\n· 参考图补精度，不解决几何",
    "分场景参考数（30 秒，可略）\n· 原图持续升；裁剪 5 张后停滞；四操作几乎不动\n· 堆参考图救不了几何错位",
    "演示（30 秒 + 2~3 分钟现场）\n· localhost:8501，七个模块\n· 路线：总览 → 单图验证 → 实验分析中心 → 案例报告\n· 断网预案：所有图表已固化在 PPT",
    "结论与边界（40 秒）\n· 能说：+0.081、TPR×10、场景依赖、1 张>15 张\n· 不能说：真实平台、未见设备泛化、与 0.92 直接比、法律结论\n· 最强证据 / 最大风险 各一句",
    "致谢（10 秒）\n· 谢谢，请提问\n· 若冷场：主动补一句下一步——多 seed 与真实平台验证",
]
for slide, note in zip(prs.slides, NOTES):
    slide.notes_slide.notes_text_frame.text = note

prs.core_properties.title = "CAMPrints 相机指纹识别：复现与融合改进"
prs.core_properties.author = "课程汇报"
prs.core_properties.comments = "复现 CAMPrints（MobiSys '25）；融合改进 M3 将 Pooled AUC 从 0.768 提升到 0.849。"
prs.save(OUTFILE)
print("saved", OUTFILE, "slides:", len(prs.slides))
