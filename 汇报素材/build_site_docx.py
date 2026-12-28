# -*- coding: utf-8 -*-
"""Generate the demo website description DOCX."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "CAMPrints 演示网站说明.docx")

NAVY = RGBColor(0x0E, 0x2A, 0x47)
ORANGE = RGBColor(0xE4, 0x57, 0x2E)
GREEN = RGBColor(0x2F, 0x9E, 0x63)
GRAY = RGBColor(0x5B, 0x6B, 0x7C)
GRAY2 = RGBColor(0x8A, 0x94, 0xA6)
INK = RGBColor(0x1C, 0x27, 0x33)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "微软雅黑"

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21.0)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.0)
sec.bottom_margin = Cm(1.9)
sec.left_margin = Cm(2.2)
sec.right_margin = Cm(2.2)

normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(10.5)
normal.font.color.rgb = INK
rpr = normal.element.get_or_add_rPr()
rfonts = rpr.find(qn("w:rFonts"))
if rfonts is None:
    rfonts = OxmlElement("w:rFonts")
    rpr.append(rfonts)
rfonts.set(qn("w:ascii"), "Calibri")
rfonts.set(qn("w:hAnsi"), "Calibri")
rfonts.set(qn("w:eastAsia"), FONT)


def set_run(run, size=10.5, bold=False, color=INK, font="Calibri"):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    r = run._element.get_or_add_rPr()
    rf = r.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        r.append(rf)
    rf.set(qn("w:ascii"), font)
    rf.set(qn("w:hAnsi"), font)
    rf.set(qn("w:eastAsia"), FONT)


def para(text="", size=10.5, bold=False, color=INK, before=0, after=6, line=1.42,
         indent=False, align=None):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    if text:
        r = p.add_run(text)
        set_run(r, size, bold, color)
    return p


def rule(color="E4572E", sz=14, after=10):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(after)
    pPr = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(sz))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color)
    pBdr.append(bottom)
    pPr.append(pBdr)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def cell_text(cell, text, size=9.2, bold=False, color=INK,
              align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.18
    r = p.add_run(text)
    set_run(r, size, bold, color)


def h1(num, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r1 = p.add_run(f"{num}  ")
    set_run(r1, 12.5, True, ORANGE)
    r2 = p.add_run(text)
    set_run(r2, 12.5, True, NAVY)


def bullet(text, size=10.2):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run(text)
    set_run(r, size, False, INK)


def callout(text):
    t = doc.add_table(rows=1, cols=1)
    t.autofit = False
    cell = t.cell(0, 0)
    cell.width = Cm(16.4)
    shade(cell, "ECF2FA")
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "24")
    left.set(qn("w:color"), "3B6FB6")
    borders.append(left)
    tcPr.append(borders)
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(5)
    p.paragraph_format.space_after = Pt(5)
    p.paragraph_format.line_spacing = 1.4
    r = p.add_run(text)
    set_run(r, 10, False, NAVY)


# ---------------- title ----------------
para("演示系统说明 · Streamlit 应用", 9.5, True, ORANGE, after=3)
para("CAMPrints 来源验证：演示网站说明", 20, True, NAVY, after=3, line=1.15)
para("本地访问 http://localhost:8501　｜　远程服务经 SSH 隧道映射", 10.5, False, GRAY, after=4)
rule()
para("配套：CAMPrints 相机指纹识别复现与融合改进（19 页 PPT / 讲解稿）　·　数据：runs/standard_clean_s42　·　2026-12",
     9, False, GRAY2, after=8)

callout("一句话定位：把 CAMPrints 的复现与融合改进做成一个可操作的“相机来源验证”工作台——给定一台相机的参考图库，"
        "对单张或批量图片给出同源分数、距离与判定，并把实验指标、ROC、消融和失败案例集中到同一个界面里。"
        "它不是反向搜图，也不是盗图判定系统。")

# ---------------- 1 ----------------
h1("1", "网站概况")
para("访问与布局", 10.6, True, NAVY, before=4, after=2)
bullet("访问方式：本机浏览器打开 http://localhost:8501。服务运行在远程服务器，经 SSH 隧道映射到本地 8501 端口；隧道断开时页面无法加载。")
bullet("页面结构：左侧为「展示模块」导航（7 个模块），主区域显示当前模块；侧栏可折叠，顶部为 Streamlit 默认工具条。")
bullet("数据目录：侧栏「实验结果目录」默认 /data2/ljy/CAMPrints-main/runs/standard_clean_s42，指标、阈值、案例都从该目录读取。")
bullet("统一口径：分数越大越支持同源；CAMPrints 平方距离单独显示；阈值只从独立校准文件读取，界面上不修改校准结果。")
bullet("演示数据：36 台实验相机、13 个场景、51,948 条测试对、5 种方法。当前注册表共 37 条：36 台实验相机（各 10 张参考图）+ 1 个自定义测试别名（4 张）。")

# ---------------- 2 ----------------
h1("2", "页面模块一览")
para("七个模块覆盖“建库 → 单图验证 → 编辑实验 → 批量筛查 → 指标复核 → 案例导出”的完整闭环。", 10.2, False, GRAY, after=5)
mods = [
    ("模块", "主要功能", "输出与说明"),
    ("总览", "一句话流程 + 三个规模指标；历史 v1 图表单独标注",
     "66 个可配置场景、37 个已注册相机、5 种方法；明确历史结果与新协议分开报告"),
    ("相机参考图库", "查看各相机参考图数量；输入别名上传同一物理相机的照片并注册；一键导入评估协议参考库",
     "单张 ≤200MB，JPG/JPEG/PNG；按内容哈希去重；注册时提取参考特征；协议库为每相机 10 张"),
    ("单图来源验证", "选参考相机 → 上传待测图 → 设置随机种子 → 运行真实模型",
     "各方法分数、阈值、同源/未匹配、平方距离、四联图与耗时；可导出验证记录 JSON"),
    ("图像编辑实验室", "在单图验证基础上，按选择顺序串联编辑场景，或追加自定义 JPEG/裁剪/旋转",
     "先预览处理前后，再推理；用于观察压缩、裁剪等操作对分数的影响"),
    ("批量来源筛查", "选择多个候选相机与多张待测图，逐对验证并排序",
     "按距离排序并显示每图 Top-K；支持 CSV 导出与“图片 × 相机”距离热力表"),
    ("实验分析中心", "读取 metrics / test_predictions / refs_1–15，展示正式实验与消融",
     "0.768→0.849 KPI、分场景 AUC、参考数曲线、ROC、交互阈值回放、耗时分布、特征 PCA"),
    ("案例与报告", "按方法与 TP/TN/FP/FN 抽取案例；回看历史交互验证报告",
     "样本 JSON、四联图（原图/处理后/去噪/残差×10）、导出 JSON"),
]
t = doc.add_table(rows=len(mods), cols=3)
t.style = "Table Grid"
t.autofit = False
widths = [Cm(2.9), Cm(7.4), Cm(6.1)]
for i, row in enumerate(mods):
    for j, val in enumerate(row):
        cell = t.cell(i, j)
        cell.width = widths[j]
        if i == 0:
            shade(cell, "0E2A47")
            cell_text(cell, val, 9.2, True, WHITE,
                      WD_ALIGN_PARAGRAPH.CENTER if j == 0 else WD_ALIGN_PARAGRAPH.LEFT)
        else:
            if i % 2 == 0:
                shade(cell, "F6F8FB")
            cell_text(cell, val, 9.0, j == 0, NAVY if j == 0 else INK)

# ---------------- 3 ----------------
h1("3", "典型使用路径")
steps = [
    ("建库", "「相机参考图库」导入评估协议参考库，或上传同一物理相机的照片注册新别名。"),
    ("单图", "「单图来源验证」选相机、上传待测图，运行后看分数、距离、阈值与四联图。"),
    ("编辑", "「图像编辑实验室」串接裁剪、JPEG、加噪等场景，观察分数与判定如何变化。"),
    ("批量", "「批量来源筛查」用多张图 × 多个候选相机排序，导出 CSV 复核。"),
    ("复核", "「实验分析中心」与「案例与报告」看总体指标、分场景 ROC、消融和失败案例。"),
]
for i, (k, v) in enumerate(steps, 1):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.35
    r1 = p.add_run(f"{i}. {k}　")
    set_run(r1, 10.2, True, ORANGE)
    r2 = p.add_run(v)
    set_run(r2, 10.2, False, INK)

# ---------------- 4 ----------------
h1("4", "技术实现")
tech = [
    ("层次", "实现方式"),
    ("前端", "Streamlit（wide 布局、侧栏 radio 导航、metric/dataframe/line_chart、文件上传与下载按钮）"),
    ("模型", "experiments.engine.Engine：CAMPrints（去噪 + 编码器 + 平方距离）、MWDCNN（PCE）、质量加权、多视角；融合分由 analyze.fusion_score 计算"),
    ("场景", "experiments.scenarios.catalog() 提供 66 个可配置场景，transform() 按选择顺序执行；随机种子默认 42"),
    ("数据", "runs/standard_clean_s42/metrics.json、test_predictions.json、calibration.json；消融目录 refs_1…refs_15"),
    ("存储", "演示数据写入 runs/demo：registry.json 保存参考图库，reports/ 保存报告 JSON 与四联图；不改动正式实验目录"),
    ("性能", "参考特征缓存 + 单查询推理；示例：查询编码约 0.41 s、匹配约 0.16 s、总计约 0.57 s（服务器 CPU）"),
    ("防护", "校准文件缺失、模型签名不一致或参考数量不一致时，只展示分数，不计算融合分与阈值判定，并在页面写明原因"),
]
t2 = doc.add_table(rows=len(tech), cols=2)
t2.style = "Table Grid"
t2.autofit = False
for i, row in enumerate(tech):
    for j, val in enumerate(row):
        cell = t2.cell(i, j)
        cell.width = Cm(2.9) if j == 0 else Cm(13.5)
        if i == 0:
            shade(cell, "0E2A47")
            cell_text(cell, val, 9.2, True, WHITE)
        else:
            cell_text(cell, val, 9.0, j == 0, NAVY if j == 0 else INK)

# ---------------- 5 ----------------
h1("5", "演示数据与当前结论")
bullet("主实验：Pooled AUC 0.768 → 0.849（+0.081）；低误报点 TPR@FPR=1% 从 0.038 提升到 0.400。")
bullet("参考图消融：融合 1 张 0.740，已高于基线 15 张的 0.735；融合 1→15 张为 0.740→0.796，收益递减。")
bullet("分场景：13 个场景中 8 个提升、7 个置信区间明确；裁剪与组合操作明确退化，是共同死角。")
bullet("五种方法：camprints、quality_weighted、mwdcnn、multiview、fusion；界面中所有分数已统一为“越大越同源”。")

# ---------------- 6 ----------------
h1("6", "边界与注意事项")
bullet("来源匹配不等于盗图结论：系统输出只是技术线索，不构成法律结论。")
bullet("残差图不是篡改定位热图：页面显示为 clip(0.5 + residual × 10) 的可视化增强，只用于观察噪声图样。")
bullet("Top-K 是检索排序，不代表已可靠匹配；批量页也明确提示这一点。")
bullet("编辑为 PIL/OpenCV 模拟，不是真实社交平台采样；上传图片属于分布外数据，阈值表现未验证。")
bullet("当前结果仅 seed 42：总体趋势不能推及每个场景，也未证明跨 seed 稳定性或统计显著性。")
bullet("模型权重训练成员不可见；不声明对训练未见设备或图片的泛化能力。")

# ---------------- 7 ----------------
h1("7", "启动与常见问题")
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(2)
p.paragraph_format.space_after = Pt(5)
r = p.add_run("streamlit run demo/app.py")
set_run(r, 10.5, True, NAVY, font="Consolas")
para("在仓库根目录执行，浏览器打开 http://localhost:8501；远程服务器需先建立 SSH 隧道。", 9.6, False, GRAY, after=6)
faq = [
    ("参考库为空？", "在「相机参考图库」点“导入评估协议中的参考图库（每相机 10 张）”，或上传照片注册新别名。"),
    ("只有分数，没有阈值/融合？", "检查侧栏实验结果目录是否包含 calibration.json，且参考数量、模型签名与校准设置一致。"),
    ("首次推理很慢？", "模型加载与参考特征缓存需要时间；之后单次查询约为半秒级。"),
    ("演示会不会改坏实验数据？", "不会。上传参考图与报告都写入 runs/demo，正式实验目录只读。"),
]
for q, a in faq:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.35
    r1 = p.add_run("· " + q + "　")
    set_run(r1, 10, True, NAVY)
    r2 = p.add_run(a)
    set_run(r2, 10, False, INK)

# ---------------- 8 ----------------
h1("8", "三分钟演示动线")
demo = [
    ("时间", "页面", "动作与话术"),
    ("0:00–0:20", "总览", "指 66 / 37 / 5 三个数，一句话说明这是复现 + 融合改进的工作台。"),
    ("0:20–1:20", "单图来源验证", "选设备 150，上传示例图，讲平方距离、融合分 24.7、阈值 1.26 与判定。"),
    ("1:20–2:20", "图像编辑实验室", "串接裁剪 + JPEG，展示处理后图像和分数变化。"),
    ("2:20–2:50", "实验分析中心", "指 0.768→0.849 与参考数消融，说明“1 张 > 15 张”的比较对象。"),
    ("2:50–3:00", "案例与报告", "打开 TP/TN 四联图，点导出 JSON 收尾。"),
]
t3 = doc.add_table(rows=len(demo), cols=3)
t3.style = "Table Grid"
t3.autofit = False
for i, row in enumerate(demo):
    for j, val in enumerate(row):
        cell = t3.cell(i, j)
        cell.width = [Cm(2.5), Cm(3.3), Cm(10.6)][j]
        if i == 0:
            shade(cell, "0E2A47")
            cell_text(cell, val, 9.2, True, WHITE)
        else:
            cell_text(cell, val, 9.0, j == 0, NAVY if j == 0 else INK)

# ---------------- 9 ----------------
h1("9", "一句话答辩口径")
callout("“这是一个把论文复现、融合改进和证据链落到可操作界面的来源验证系统：秒级给出单图或批量的同源分数与判定，"
        "也能把 51,948 条测试对的指标、消融和失败案例放在同一处复核；但它输出的是技术线索，不是盗图或法律结论。”")

# footer
footer = sec.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("CAMPrints 演示网站说明　·　http://localhost:8501　·　第 ")
set_run(r, 8.5, False, GRAY2)
run = fp.add_run()
set_run(run, 8.5, False, GRAY2)
f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
run._r.append(f1); run._r.append(it); run._r.append(f2)
r2 = fp.add_run(" 页")
set_run(r2, 8.5, False, GRAY2)

doc.core_properties.title = "CAMPrints 演示网站说明"
doc.core_properties.author = "课程汇报"
doc.core_properties.comments = "localhost:8501 上 CAMPrints 来源验证 Streamlit 演示系统的模块、技术实现与使用说明。"
doc.save(OUT)
print("saved", OUT)
