# -*- coding: utf-8 -*-
"""Generate the speaker script DOCX for the 19-slide deck."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "CAMPrints 汇报讲解稿（约15分钟）.docx")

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


def set_run(run, size=10.5, bold=False, color=INK, italic=False):
    run.font.name = "Calibri"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), "Calibri")
    rfonts.set(qn("w:hAnsi"), "Calibri")
    rfonts.set(qn("w:eastAsia"), FONT)


def para(text="", size=10.5, bold=False, color=INK, before=0, after=6, line=1.4,
         indent=False, align=None, italic=False):
    par = doc.add_paragraph()
    pf = par.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        par.alignment = align
    if text:
        r = par.add_run(text)
        set_run(r, size, bold, color, italic)
    return par


def rule(color="E4572E", sz=14):
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(4)
    par.paragraph_format.space_after = Pt(10)
    pPr = par._p.get_or_add_pPr()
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


def table_cell(cell, text, size=9.5, bold=False, color=INK, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    par = cell.paragraphs[0]
    par.alignment = align
    par.paragraph_format.space_before = Pt(2)
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.line_spacing = 1.15
    r = par.add_run(text)
    set_run(r, size, bold, color)


def section(idx, title, time_note, scene, script, tip=None):
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(16)
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.keep_with_next = True
    r = par.add_run(f"第 {idx} 页｜{title}")
    set_run(r, 13, True, NAVY)
    para(f"{time_note}　·　{scene}", 9, False, GRAY2, after=5, line=1.15)
    para(script, 10.5, False, INK, after=4, indent=True)
    if tip:
        para("【提示】" + tip, 9.2, False, ORANGE, after=2, line=1.3)


# ---------------- title block ----------------
para("课程汇报 · 配套讲解稿", 9.5, True, ORANGE, after=4)
para("CAMPrints 相机指纹识别：复现与融合改进", 21, True, NAVY, after=4, line=1.15)
para("逐页讲稿 ｜ 建议 15 分钟（讲解约 12 分钟 + 现场演示约 3 分钟）", 11, False, GRAY, after=6)
rule()

meta = doc.add_table(rows=3, cols=2)
meta.alignment = WD_TABLE_ALIGNMENT.LEFT
meta.autofit = False
widths = [Cm(3.4), Cm(13.0)]
for row in meta.rows:
    for i, w in enumerate(widths):
        row.cells[i].width = w
rows = [("配套文件", "CAMPrints 相机指纹识别系统 · 复现与融合改进实验展示.pptx（19 页，含备注）"),
        ("数据与素材", "runs/standard_clean_s42 · runs/refs_1/3/5/10/15 · 汇报素材/"),
        ("汇报结构", "问题 → 原理 → 复现 → 实验 → 诊断 → 改进 → 边界")]
for i, (k, v) in enumerate(rows):
    table_cell(meta.cell(i, 0), k, 9.3, True, NAVY)
    table_cell(meta.cell(i, 1), v, 9.3, False, GRAY)
table_cell(meta.cell(0, 0), "配套文件", 9.3, True, NAVY)

para("", after=2)
para("使用说明", 11, True, NAVY, before=6, after=4)
for t in ["每节标注页码、标题和建议时长。正文是第一人称口播稿，可以直接照读，也可以按自己的语气删减。",
          "时间紧张时，优先跳过第 11、16 页；时间宽裕时，用第 14 页公式与第 15 页数字展开。",
          "现场演示（第 17 页）若无法连接，直接回放本 PPT 的 ROC、热力图与案例页，不影响主线。"]:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(t)
    set_run(r, 9.8, False, INK)

para("时间分配", 11, True, NAVY, before=12, after=5)
plan = [
    ("阶段", "页码", "时长", "目标"),
    ("开场 · 结论先行", "1–2", "1 分 10 秒", "让评委先记住三个数"),
    ("背景 · 原理", "3–6", "3 分 20 秒", "讲清“为什么可行”"),
    ("方法 · 实验", "7–12", "4 分 10 秒", "用统一协议和数据说话"),
    ("改进验证", "13–16", "3 分钟", "证据分级，敢说不足"),
    ("演示", "17", "2–3 分钟", "真实系统回放（可降级）"),
    ("结论 · 边界", "18–19", "50 秒", "能说什么、不能说什么"),
]
t = doc.add_table(rows=len(plan), cols=4)
t.style = "Table Grid"
t.autofit = False
col_w = [Cm(4.2), Cm(2.0), Cm(3.2), Cm(7.0)]
for i, row in enumerate(plan):
    for j, val in enumerate(row):
        cell = t.cell(i, j)
        cell.width = col_w[j]
        if i == 0:
            shade(cell, "0E2A47")
            table_cell(cell, val, 9.3, True, WHITE,
                       WD_ALIGN_PARAGRAPH.CENTER if j else WD_ALIGN_PARAGRAPH.LEFT)
        else:
            if i % 2 == 0:
                shade(cell, "F6F8FB")
            table_cell(cell, val, 9.3, j == 0, INK,
                       WD_ALIGN_PARAGRAPH.CENTER if j in (1, 2) else WD_ALIGN_PARAGRAPH.LEFT)
para("合计约 15 分钟；若现场演示不可用，讲解部分约 12 分钟。", 9, False, GRAY2, before=4, after=0)

doc.add_page_break()

# ---------------- per-slide scripts ----------------
section(1, "封面 · 让照片自己「开口」", "0:00–0:20", "封面页",
        "各位老师好，我汇报的题目是《让照片自己「开口」——CAMPrints 相机指纹识别的复现与融合改进》。"
        "这次汇报做三件事：复现一篇 MobiSys 2025 的论文，在同一套数据上比较五种方法，再验证三个候选改进。"
        "最后只有一个改进真正站住了。下面用十五分钟，把过程和证据讲清楚。",
        "站定，语速放慢；「只有一个改进真正站住了」是第一处悬念，可以停顿半秒。")

section(2, "一页看懂 · 先给结论", "0:20–1:10", "KPI 与主线",
        "先给结论。融合方案把 13 个场景的总体 Pooled AUC 从 0.768 提到 0.849，提升 0.081；"
        "在百分之一的误报率下，同源检出率从 3.8% 提到 40%，大约十倍。右边这张卡片更有意思："
        "融合只用 1 张参考图，就超过了基线用 15 张。中间这条链就是今天的结构：问题、复现、实验、诊断、交付。"
        "三项改进里，M3 融合站住了，M1 质量加权只涨了 0.005，M2 多视角总体反而更低。先记住这句话，后面都是证据。",
        "手指依次点过三张 KPI 卡；最后一句是全片总纲，放慢。")

section(3, "研究背景 · 指纹为什么能证明来源", "1:10–2:00", "背景与参考图示例",
        "为什么说照片能自己开口？相机传感器在制造时有微小差异，会留下固定的噪声图样，叫 PRNU，可以理解成相机的指纹。"
        "图片在网上被裁剪、压缩、调色后，这个指纹会被削弱，但往往抹不干净。CAMPrints 的做法是："
        "同一台相机给十张参考图，建一个参考指纹；可疑图再和它比距离。右边这些参考图内容完全不同——有天空、有室内、有静物——"
        "但都来自同一台相机。系统识别的是相机，不是内容。",
        "右下残差小图只作为「指纹长什么样」的引子，细节留到第 6 页；右上角 0.92 只作背景，不展开。")

section(4, "复现对象 · 五方法同台", "2:00–2:40", "复现对象与方法表",
        "具体复现对象是 CAMPrints 原文方法：深度去噪加编码器，把残差压成 1024 维指纹，再用平方距离比对。"
        "数据用 SOCRatES、Eurecom 子集，36 台相机；clean 协议做了哈希去重，参考、校准、测试三段隔离。"
        "除了基线，我们还放进来四个方法：质量加权 M1、原仓库的 MWDCNN、多视角 M2、融合 M3。"
        "所有分数统一成越大越同源，方便同台比较。",
        "表格里橙色一行是重点验证对象；「统一口径」是后面所有比较成立的前提。")

section(5, "系统框架 · 四段式流水线", "2:40–3:30", "流程图",
        "系统可以拆成四段。第一段数据：每台十张参考建库，校准集只用来拟合融合器和选阈值，测试集只评测。"
        "第二段两个分支：CAMPrints 走去噪、残差、编码器、平方距离；MWDCNN 走 PCE 互相关。"
        "第三段融合：先标准化，再用校准集拟合的逻辑回归合成一个分数，阈值 1.26 判同源还是异源。"
        "第四段评估：总体 AUC、低误报 TPR、逐场景和案例。这里最关键的是防泄漏：融合器、标准化参数和阈值只由校准集学习，测试集完全不参与。",
        "「防泄漏」那条橙色条要重读一遍；如果老师追问方法细节，先讲校准集隔离，再讲指标。")

section(6, "原理可视化 · 把照片拆到噪声残差", "3:30–4:20", "四联图",
        "这张图是我觉得最直观的。最左边是一张真实照片，然后模拟裁剪，经过网络去噪重建，最右边是放大十倍的噪声残差。"
        "你能看到残差里有明显的细纹，这就是指纹的原材料。两点提醒：第一，残差不是纯 PRNU，也混着场景纹理；"
        "第二，它不是篡改定位热图，只是来源线索。图里的四张产物都是我们用仓库权重在本地 CPU 上真实推理出来的，不是示意。",
        "这是全片最有画面感的一页，可以停两秒让大家看清残差；「真实推理、不是示意」要强调。")

section(7, "实验设置 · 36 台相机 × 13 种编辑", "4:20–5:10", "规模、参考图库与划分",
        "实验规模：36 台真实相机，13 个模拟编辑场景，每台十张参考图，测试对 51,948 条，同源异源各一半。"
        "13 个场景覆盖调色、桶形畸变、加噪、裁剪、旋转、透视、模糊、中值、JPEG 和两种组合操作。"
        "划分上参考、校准、测试互不重叠。需要说明：这些编辑是用 PIL、OpenCV 显式模拟的，不是真实社交平台采样，所以结论不外推到真实传播。",
        "底部「注意」一句不要省，这是结论边界的第一道说明；参考图库可指一下「内容各异、相机相同」。")

section(8, "主实验 · 0.768 → 0.849", "5:10–6:10", "主结果图与表",
        "主结果在这。左边五种方法的 Pooled AUC，右边是百分之一误报率下的检出率。"
        "基线 0.768，融合 0.849，提升 0.081，两个置信区间不重叠。低误报点更夸张：从 0.038 到 0.400。"
        "M1 是 0.773，基本没动；MWDCNN 总体只有 0.711，但低误报点 0.396，很强；M2 总体 0.687，比基线低。"
        "这里先埋个伏笔：MWDCNN 是总体弱、低误报强，融合吃的就是这种互补。",
        "两个置信区间不重叠，是「提升不是噪声」的关键证据；表里「读数」列可以快速带过。")

section(9, "逐场景诊断 · 哪里涨、哪里退", "6:10–7:10", "ΔAUC 图与热力图",
        "把 13 个场景拆开看。8 个提升，其中 7 个置信区间明确大于 0：中值滤波 +0.139，调色 +0.112，JPEG +0.110，模糊 +0.093。"
        "4 个场景证据不足，2 个明确退化：裁剪 0.75 和四操作组合。右边的热力图能看到，融合在 8 个场景里是最高分。"
        "所以一句话：增益主要来自色彩、滤波、压缩类，几何编辑是共同死角。",
        "这一页是「诊断」的核心；先讲绿色，再讲灰色，最后讲红色，顺序不要乱。")

section(10, "为什么提升 · 两条 ROC 的互补", "7:10–7:50", "三组 ROC",
        "为什么能提升？看三组 ROC。原图场景两者都强，融合在低误报区继续抬高；中值滤波里 MWDCNN 明显更强，融合吸收了它的排序能力；"
        "裁剪场景两者都掉到 0.5 到 0.7，融合没有增益，甚至略降。所以融合不是全能，它吃的是两条分数在不同场景的互补。"
        "这也解释了 M2：多视角在裁剪里能到 0.747，比基线 0.684 好，但其他场景拖累太大。",
        "如果时间紧，只讲中值滤波和裁剪两组；「互补而不是全能」是本页结论。")

section(11, "分数解读 · 距离重叠与融合分离", "7:50–8:20", "双直方图",
        "这张图解释分数本身。左边原始距离：同源中位数 49，异源 127，但分布重叠很大，单一阈值很难同时兼顾低误报和高检出。"
        "右边融合分：同源整体被推到阈值右侧，百分之一误报时检出 40%。阈值 1.26 来自独立校准集。"
        "记住一点：融合分是可排序的判别分，不是概率。",
        "时间紧可跳过本页，只保留一句「阈值来自校准集，分数不是概率」。")

section(12, "真实案例 · 同源与异源各一例", "8:20–9:00", "两张案例卡",
        "两个真实案例。左边同源：查询图和参考库 #150，参考图内容完全不同，距离 38.6，融合分 24.7，远大于阈值，判对。"
        "右边异源：查询是蓝椅子，参考库 #103 是白墙开关，距离 500.4，融合分 -11.5，判对。"
        "这两个例子说明，它比的是相机，不是内容。",
        "让观众先看两张图的内容差异，再报分数；案例比数字更有说服力。")

section(13, "三项改进 · 证据分级", "9:00–10:00", "三张裁决卡",
        "三项改进放在一起，按证据分级。M1 质量加权 0.773，只涨 0.005，TPR 0.042，方向合理但没有结构性优势，证据不足。"
        "M2 多视角 0.687，总体 -0.081，但几何场景局部更好，只能作为定向候选。"
        "M3 融合 0.849，+0.081，TPR 0.4，七个场景明确提升，强证据。"
        "所以取舍很清楚：主推 M3，M1 可选，M2 只在几何场景定向尝试，不写进全局改进。",
        "这一页要敢说「两个没站住」；评委更认可有证据分级的取舍，而不是三个都吹成亮点。")

section(14, "融合实现 · 校准集隔离", "10:00–10:50", "融合流程图与参数",
        "融合器本身很简单：两路分数先按校准集的均值和方差做标准化，再用逻辑回归合成。"
        "系数 1.40 和 3.32，PCE 权重约是 CAMPrints 的 2.4 倍，因为它在滤波、压缩、颜色类更强。阈值 1.26。"
        "所有参数都来自校准集，测试集不参与任何选择。最后强调：融合分可以排序、可以比较，但不是概率。",
        "公式只需念到「1.40 乘 z1 加 3.32 乘 z2 加 0.81」；重点讲权重为什么偏向 PCE 与隔离设计。")

section(15, "参考图消融 · 1 张 > 15 张", "10:50–11:30", "参考数曲线与表",
        "参考图消融。横轴是每台参考图的数量，从 1 到 15。融合从 0.740 到 0.796，提升 0.055；基线几乎是平的。"
        "注意两个数：融合只用 1 张是 0.740，已经高于基线用 15 张的 0.735。而且收益在递减，1 到 3 张涨 0.034，5 到 10 张只有 0.006。"
        "说明参考图补的是指纹估计精度，是有上限的。",
        "强调比较对象：融合 1 张 vs 基线 15 张；同一方法内 1→15 仍是上升的，不矛盾。")

section(16, "分场景参考数 · 救不了几何", "11:30–12:00", "三场景曲线",
        "再看分场景。原图场景参考图越多越好；裁剪场景 5 张后基本停滞，融合甚至回落；四操作几乎不动。"
        "一句话：堆参考图救不了几何错位。这也和前面的诊断一致，几何编辑需要对齐或多视角这类专门手段。",
        "时间紧可与第 15 页合并，只讲「原图升、裁剪停、四操作平」。")

section(17, "可交互演示 · localhost:8501", "12:00–12:30（演示另计 2–3 分钟）", "演示系统界面地图",
        "演示系统是一个本地 Streamlit 应用，8501 端口，七个模块：总览、参考图库、单图验证、编辑实验室、批量筛查、实验分析中心、案例报告。"
        "现场我会走一遍单图验证和实验分析中心，大约三分钟。如果网络或环境出问题，所有关键图表已经固化在 PPT 里，不影响汇报。",
        "先确认浏览器已打开再讲这一页；演示时只读，不改实验结果。")

section(18, "结论与边界 · 能说与不能说", "12:30–13:10", "两栏结论 + 交付物",
        "最后是边界。能说的是：融合总体有效，提升 0.081，低误报十倍；效果依赖场景；参考图 1 到 15 张相关上升，1 张就超基线 15 张；"
        "M1 和 M2 不作为独立贡献。不能说的是：没在真实平台验证；不能声明泛化到未见设备；"
        "不能拿总体 AUC 代表每个场景，也不能和论文 0.92 直接比；融合分不是概率，同源判定也不是法律结论。",
        "这一页主动说局限，反而加分；「最强证据」「最大风险」两句话可以作为收束。")

section(19, "致谢 · Q&A", "13:10–13:20", "封底",
        "我的汇报到这里，谢谢各位老师，欢迎提问。",
        "若冷场，主动补一句：下一步会做多 seed 重复与真实平台外部验证。")

# ---------------- FAQ ----------------
doc.add_page_break()
para("附录 A｜答辩 FAQ（按需使用）", 16, True, NAVY, after=3)
para("建议只准备前 6 个；回答时先给结论，再给一句证据。", 9.5, False, GRAY, after=8)

faqs = [
    ("Q1　为什么不直接和论文的 0.92 比？",
     "口径不同。论文的数据划分、场景集合、指标定义都和我们的 clean 协议不一样；我们做的是统一协议下的横向比较，"
     "所以只用 0.92 作背景，不用它来宣称「达到论文水平」。"),
    ("Q2　0.849 和 0.400 分别怎么解释？",
     "Pooled AUC 是跨 13 个场景、51,948 条测试对的总体排序能力，0.849 可以理解为随机取一对同源、异源样本，"
     "同源分数更高的概率约 85%。TPR@1% 是低误报工作点：100 个异源对里误报 1 个时，同源能检出 40%。后者更接近「能不能用」。"),
    ("Q3　为什么融合里 PCE 的权重是 CAMPrints 的 2.4 倍？",
     "逻辑回归是在标准化之后拟合的，系数反映特征在校准集上的边际贡献。clean 协议下 MWDCNN 在滤波、压缩、颜色类区分力更强，"
     "所以权重大；CAMPrints 分支提供互补和兜底。权重不是人为设定，是校准集拟合出来的。"),
    ("Q4　多视角 M2 为什么总体反而低？",
     "它把中心图切五个子区域做跨区匹配，强依赖局部对应。原图、调色这类场景下子区域匹配噪声大，拖低整体；"
     "但在裁剪、旋转、透视等几何场景有局部优势，例如裁剪 0.747 对基线 0.684。所以只作为几何专项候选，不做全局替代。"),
    ("Q5　「1 张 > 15 张」不矛盾吗？",
     "这里比的是融合用 1 张和基线用 15 张。融合借了 MWDCNN 的互补信息，1 张就有 0.740；基线只靠指纹距离，15 张才 0.735。"
     "不是「参考图无用」：同一方法内 1 到 15 张仍然上升，+0.055，只是融合把起点抬高、且收益递减。"),
    ("Q6　数据泄漏怎么防？",
     "参考、校准、测试三段隔离；标准化参数、回归系数、融合阈值只在校准集上拟合；测试集只做最终评测；图像做了哈希去重。"
     "所有逐样本分数、阈值和判定都保存在 runs 目录，可复核。"),
    ("Q7　这个方法能直接商用、或者判定盗图吗？",
     "不能。当前是模拟编辑和实验室数据；真实平台有截图、二次压缩、翻拍、多图拼接，分布不同；融合分是判别分不是概率；"
     "同源判定只是技术线索，不构成法律结论。"),
    ("Q8　为什么几何编辑是共同死角？",
     "裁剪、旋转、透视会改变像素的空间对应，引入重采样，PRNU 的高频相关性被破坏；参考指纹和查询残差对不齐，"
     "分数融合解决不了错位，需要几何对齐或多视角匹配这类专门手段。"),
    ("Q9　你的创新点是什么？",
     "不是提出新网络，而是把三项候选改进放在同一协议下严格对照，给出证据分级：融合 M3 有效，M1 收益微弱，M2 仅几何场景有效。"
     "同时补齐校准、配对 bootstrap、参考数消融和可交互演示，强调可复现与结论边界。"),
    ("Q10　如果继续做，下一步是什么？",
     "三个方向：多 seed 重复确认稳定性；几何场景定向优化，比如对齐或多视角融合；真实平台数据的外部验证。"
     "另外可以把融合输出标定成更可解释的置信度。"),
]
for q, a in faqs:
    para(q, 10.8, True, NAVY, before=8, after=2)
    para(a, 10.2, False, INK, after=2, indent=True)

para("附录 B｜现场演示流程卡", 14, True, NAVY, before=16, after=5)
steps = [
    ("0. 准备", "提前 10 分钟启动隧道与 Streamlit；浏览器打开 localhost:8501，确认数据目录可读。"),
    ("1. 总览（20 秒）", "指 KPI 与五种方法；一句话说明数据来自 clean 主实验。"),
    ("2. 单图验证（60 秒）", "选相机 #150 → 上传示例图 → 串接裁剪 / JPEG → 点验证 → 讲距离、融合分、阈值与判定。"),
    ("3. 实验分析中心（60 秒）", "切场景 ROC → 阈值回放 → 参考数消融；对应 PPT 第 10、15 页。"),
    ("4. 案例与报告（30 秒）", "打开 TP/TN/FP/FN 案例，展示四联图，导出验证 JSON。"),
    ("5. 收尾", "回到 PPT 第 18 页讲边界；演示只读，不改实验结果。"),
]
for k, v in steps:
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.3
    r1 = p.add_run(k + "　")
    set_run(r1, 10, True, ORANGE)
    r2 = p.add_run(v)
    set_run(r2, 10, False, INK)

para("附录 C｜控场提示", 14, True, NAVY, before=14, after=5)
for t in ["每页只讲一个结论；数字点到为止，把解释留给图表。",
          "遇到不会的问题，先确认问题边界，再用「本轮数据能支持什么」回答，不硬编。",
          "第 9、13、18 页是评委最容易追问的地方，提前把三条关键数字记熟：0.081、0.400、1 张 > 15 张。"]:
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.space_after = Pt(3)
    p.paragraph_format.line_spacing = 1.3
    r = p.add_run(t)
    set_run(r, 10, False, INK)

# footer with page number
footer = sec.footer
fp = footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run("CAMPrints 复现与融合改进 · 讲解稿　·　第 ")
set_run(r, 8.5, False, GRAY2)
run = fp.add_run()
set_run(run, 8.5, False, GRAY2)
fld1 = OxmlElement("w:fldChar"); fld1.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve"); instr.text = "PAGE"
fld2 = OxmlElement("w:fldChar"); fld2.set(qn("w:fldCharType"), "end")
run._r.append(fld1); run._r.append(instr); run._r.append(fld2)
r2 = fp.add_run(" 页")
set_run(r2, 8.5, False, GRAY2)

doc.core_properties.title = "CAMPrints 汇报讲解稿（约 15 分钟）"
doc.core_properties.author = "课程汇报"
doc.core_properties.comments = "配套 19 页 PPT 的逐页讲稿、时间分配、答辩 FAQ 与演示流程卡。"
doc.save(OUT)
print("saved", OUT)
