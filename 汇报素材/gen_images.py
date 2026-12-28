# -*- coding: utf-8 -*-
"""Compose photo-based assets: pipeline strip, dataset gallery, example cards, cover art."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "汇报素材")
DS = os.path.join(ROOT, "Dataset")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei"],
    "axes.unicode_minus": False,
    "figure.facecolor": "white",
})

def load(name, size=None):
    im = Image.open(os.path.join(DS, name)).convert("RGB")
    if size:
        im = im.resize(size, Image.LANCZOS)
    return im

def center_square(im, side=480):
    w, h = im.size
    s = min(w, h)
    x, y = (w - s) // 2, (h - s) // 2
    return im.crop((x, y, x + s, y + s)).resize((side, side), Image.LANCZOS)

# ---------- 1. pipeline strip ----------
names = ["original", "processed", "denoised", "residual_gain10"]
titles = ["① 查询图（中心 512）", "② 模拟编辑：随机裁剪 50%", "③ 网络去噪重建", "④ 噪声残差 ×10（设备线索）"]
subs = ["待验证的照片", "模拟平台传播中的编辑", "剥离画面内容后的低频重建", "残差里的细纹即相机“指纹”线索"]
fig, axes = plt.subplots(1, 4, figsize=(12.6, 3.55))
for ax, n, t, s_ in zip(axes, names, titles, subs):
    im = Image.open(os.path.join(ROOT, "runs/visual_demo", n + ".png")).convert("RGB")
    ax.imshow(im)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#D5DCE5"); sp.set_linewidth(1)
    ax.set_title(t, fontsize=12.5, fontweight="bold", loc="left", pad=8)
    ax.set_xlabel(s_, fontsize=9.8, color="#5B6B7C", labelpad=6)
for i in range(3):
    fig.text(0.255 + i * 0.2475, 0.42, "→", fontsize=22, color="#3B6FB6", ha="center", va="center")
fig.suptitle("一张照片在系统里的旅程：编辑 → 去噪 → 残差 = 指纹原材料", fontsize=14.5,
             fontweight="bold", x=0.012, ha="left", y=1.06)
fig.tight_layout(w_pad=1.6)
fig.savefig(os.path.join(OUT, "pipeline.png"), dpi=200, bbox_inches="tight", pad_inches=0.18)
plt.close(fig)
print("saved pipeline.png")

# ---------- 2. dataset gallery ----------
proto = json.load(open(os.path.join(ROOT, "runs/protocol_v2_clean.json"), encoding="utf-8"))
pools = proto["pools"]
devs = ["101", "103", "137", "138", "147", "150", "166", "177", "190"]
fig, axes = plt.subplots(2, 4, figsize=(10.4, 5.2))
sel = [("150", "Eurecom_150_picFG_015.jpg"), ("147", "Eurecom_147_picFG_012.jpg"),
       ("137", "Eurecom_137_picFG_039.jpg"), ("190", "Eurecom_190_picFG_001.jpg"),
       ("103", "Eurecom_103_picFG_026.jpg"), ("138", "Eurecom_138_picFG_037.jpg"),
       ("166", "Eurecom_166_picFG_001.jpg"), ("177", "Eurecom_177_picFG_035.jpg")]
for ax, (dev, f) in zip(axes.ravel(), sel):
    im = center_square(load(f))
    ax.imshow(im)
    ax.set_xticks([]); ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#FFFFFF"); sp.set_linewidth(3)
    ax.set_title(f"相机 #{dev}", fontsize=10.5, pad=5, color="#2A3542")
fig.suptitle("SOCRatES / Eurecom 子集：36 台真实相机，每台 10 张参考图", fontsize=13,
             fontweight="bold", x=0.012, ha="left", y=1.0)
fig.tight_layout(w_pad=1.2, h_pad=1.6)
fig.savefig(os.path.join(OUT, "gallery.png"), dpi=220, bbox_inches="tight", pad_inches=0.12)
plt.close(fig)
print("saved gallery.png")

# ---------- 3. example query + refs strips ----------
rows = json.load(open(os.path.join(ROOT, "runs/standard_clean_s42/test_predictions.json"), encoding="utf-8"))
same = next(x for x in rows if x["query"] == "Eurecom_150_picFG_029.jpg" and x["scene"] == "base_0" and x["same"] == 1)
diff = next(x for x in rows if x["query"] == "Eurecom_190_picFG_010.jpg" and x["scene"] == "base_0" and x["reference_device"] == "103")

def refs_strip(refs, path):
    thumbs = [center_square(Image.open(os.path.join(DS, r)).convert("RGB"), 150) for r in refs]
    cols, rows = 5, 2
    W = 150 * cols + 8 * (cols - 1)
    H = 150 * rows + 8 * (rows - 1)
    strip = Image.new("RGB", (W, H), "#FFFFFF")
    for i, t in enumerate(thumbs[: cols * rows]):
        x = (i % cols) * 158
        y = (i // cols) * 158
        strip.paste(t, (x, y))
    strip.save(path, quality=92)

center_square(load(same["query"]), 640).save(os.path.join(OUT, "ex_same_query.jpg"), quality=92)
refs_strip(same["references"], os.path.join(OUT, "ex_same_refs.jpg"))
center_square(load(diff["query"]), 640).save(os.path.join(OUT, "ex_diff_query.jpg"), quality=92)
refs_strip(diff["references"], os.path.join(OUT, "ex_diff_refs.jpg"))
print("saved example cards")

# ---------- 4. cover art: darkened residual ----------
res = Image.open(os.path.join(ROOT, "runs/visual_demo/residual_gain10.png")).convert("RGB")
w, h = res.size
# vertical crop to portrait-ish panel
cw = int(h * 0.62)
x0 = int((w - cw) * 0.55)
panel = res.crop((x0, 0, x0 + cw, h)).resize((1000, 1600), Image.LANCZOS)
arr = np.asarray(panel).astype(np.float32) / 255.0
# desaturate & darken toward navy
gray = arr.mean(axis=2, keepdims=True)
arr2 = 0.35 * arr + 0.65 * gray
navy = np.array([14, 42, 71], dtype=np.float32) / 255.0
mix = 0.78
out = arr2 * (1 - mix) * 0.85 + navy[None, None, :] * mix
# add soft radial light
yy, xx = np.mgrid[0:1600, 0:1000]
cx, cy = 520, 720
r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / 900.0
glow = np.clip(1.25 - r, 0.55, 1.05)
out = np.clip(out * glow[:, :, None], 0, 1)
Image.fromarray((out * 255).astype(np.uint8)).save(os.path.join(OUT, "cover_art.png"))
print("saved cover_art.png")

# ---------- 5. small icon-ish thumbnails for method cards (optional) ----------
Image.open(os.path.join(DS, "Eurecom_150_picFG_001.jpg")).convert("RGB").resize((760, 760), Image.LANCZOS).save(
    os.path.join(OUT, "photo_sample.jpg"), quality=90)
print("done")
