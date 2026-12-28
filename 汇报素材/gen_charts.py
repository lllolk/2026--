# -*- coding: utf-8 -*-
"""Generate all charts/images for the CAMPrints course-report deck."""
import json, os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "汇报素材")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Microsoft YaHei", "SimHei"],
    "axes.unicode_minus": False,
    "axes.edgecolor": "#D5DCE5",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.color": "#E9EEF4",
    "grid.linewidth": 0.8,
    "axes.axisbelow": True,
    "xtick.color": "#44515F",
    "ytick.color": "#44515F",
    "axes.labelcolor": "#2A3542",
    "text.color": "#1C2733",
    "legend.frameon": False,
    "figure.facecolor": "white",
    "savefig.facecolor": "white",
    "figure.dpi": 200,
})

C = {"camprints": "#3B6FB6", "quality_weighted": "#6BAF6E", "mwdcnn": "#E0A83C",
     "multiview": "#9B7BB8", "fusion": "#E4572E"}
L = {"camprints": "CAMPrints 基线", "quality_weighted": "质量加权 M1", "mwdcnn": "MWDCNN",
     "multiview": "多视角 M2", "fusion": "融合 M3"}
SCENE = {"base_0": "原图", "base_1": "调色", "base_2": "桶形畸变", "base_3": "加噪",
         "base_4": "裁剪 0.75", "base_5": "旋转+裁剪", "base_6": "透视+裁剪",
         "base_7": "亮度调色", "base_8": "高斯模糊", "base_9": "中值滤波",
         "base_10": "JPEG Q80", "combo_1_2_3_4": "四操作组合Ⅰ", "combo_7_6_8_5": "四操作组合Ⅱ",
         "crop_0.5": "裁剪 0.5"}
GREEN, RED, GRAY = "#2F9E63", "#C0392B", "#8A94A6"

metrics = pd.read_csv(os.path.join(ROOT, "runs/standard_clean_s42/metrics.csv"))
mjson = json.load(open(os.path.join(ROOT, "runs/standard_clean_s42/metrics.json"), encoding="utf-8"))
paired = json.load(open(os.path.join(ROOT, "runs/comparison/paired_ablation.json"), encoding="utf-8"))

def save(fig, name, pad=0.15):
    fig.savefig(os.path.join(OUT, name), dpi=200, bbox_inches="tight", pad_inches=pad)
    plt.close(fig)
    print("saved", name)

# ---------- 1. pooled AUC + TPR panels ----------
pool = metrics[metrics.scene == "ALL_POOLED"].set_index("method")
order = ["camprints", "quality_weighted", "mwdcnn", "multiview", "fusion"]
fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.1), gridspec_kw={"width_ratios": [1.55, 1]})
ax = axes[0]
ys = np.arange(len(order))[::-1]
for y, m in zip(ys, order):
    row = pool.loc[m]
    lo, hi = json.loads(row["auc_device_bootstrap_ci95"])
    ax.barh(y, row["auc"], height=0.58, color=C[m], alpha=0.92,
            edgecolor="white", linewidth=0.6, zorder=3)
    ax.errorbar(row["auc"], y, xerr=[[row["auc"] - lo], [hi - row["auc"]]],
                fmt="none", ecolor="#2A3542", elinewidth=1.4, capsize=4, zorder=4)
    ax.text(hi + 0.012, y, f"{row['auc']:.3f}", va="center", ha="left",
            fontsize=12.5, fontweight="bold", color="#1C2733")
ax.set_yticks(ys)
ax.set_yticklabels([L[m] for m in order], fontsize=12)
ax.set_xlim(0.55, 1.02)
ax.set_xlabel("Pooled AUC（越大越好）", fontsize=11.5)
ax.grid(axis="y", visible=False)
ax.axvline(pool.loc["camprints", "auc"], color=C["camprints"], lw=1.1, ls=(0, (4, 3)), alpha=0.55, zorder=1)
ax.annotate("+0.081", xy=(0.85, 0.5), xycoords=("data", "axes fraction"),
            fontsize=15, fontweight="bold", color=C["fusion"], ha="center")
ax.annotate("vs 基线", xy=(0.85, 0.34), xycoords=("data", "axes fraction"),
            fontsize=10.5, color=C["fusion"], ha="center")
ax.set_title("① 五种方法的 pooled AUC（含设备聚类 bootstrap 95% CI）", fontsize=13.5,
             fontweight="bold", loc="left", pad=12)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)

ax = axes[1]
tpr = [pool.loc[m, "tpr_at_fpr_001"] for m in order]
bars = ax.bar(range(len(order)), tpr, color=[C[m] for m in order], width=0.62,
              edgecolor="white", linewidth=0.6, zorder=3)
for i, v in enumerate(tpr):
    ax.text(i, v + 0.012, f"{v:.3f}", ha="center", fontsize=11.5, fontweight="bold")
ax.set_xticks(range(len(order)))
ax.set_xticklabels(["基线", "M1", "MWDCNN", "M2", "M3"], fontsize=11.5)
ax.set_ylim(0, 0.47)
ax.set_ylabel("TPR@FPR=1%", fontsize=11.5)
ax.grid(axis="x", visible=False)
ax.set_title("② 低误报工作点（FPR=1%）", fontsize=13.5, fontweight="bold", loc="left", pad=12)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.tight_layout(w_pad=3.0)
save(fig, "chart_main.png")

# ---------- 2. scene delta chart ----------
fig, ax = plt.subplots(figsize=(8.4, 5.3))
fus = [p for p in paired if p["method"] == "fusion" and p["scene"] in SCENE]
fus.sort(key=lambda p: p["delta_auc"])
ys = np.arange(len(fus))
for y, p in zip(ys, fus):
    lo, hi = p["paired_device_bootstrap_ci95"]
    if lo > 0:
        col = GREEN
    elif hi < 0:
        col = RED
    else:
        col = GRAY
    ax.barh(y, p["delta_auc"], height=0.6, color=col, alpha=0.9,
            edgecolor="white", linewidth=0.5, zorder=3)
    ax.errorbar(p["delta_auc"], y, xerr=[[p["delta_auc"] - lo], [hi - p["delta_auc"]]],
                fmt="none", ecolor="#2A3542", elinewidth=1.2, capsize=3, zorder=4)
    xpos = hi + 0.006 if p["delta_auc"] >= 0 else lo - 0.006
    ax.text(xpos, y, f"{p['delta_auc']:+.3f}", va="center",
            ha="left" if p["delta_auc"] >= 0 else "right", fontsize=10.5, color="#1C2733")
ax.axvline(0, color="#6B7684", lw=1)
ax.set_yticks(ys)
ax.set_yticklabels([SCENE[p["scene"]] for p in fus], fontsize=11.5)
ax.set_xlabel("融合 M3 相对 CAMPrints 基线的 ΔAUC（配对设备 bootstrap 95% CI）", fontsize=11)
ax.grid(axis="y", visible=False)
ax.set_xlim(-0.06, 0.245)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=GREEN, label="明确提升（CI>0）"),
                   Patch(color=GRAY, label="证据不足（CI 跨 0）"),
                   Patch(color=RED, label="明确退化（CI<0）")],
          loc="lower right", fontsize=10.5)
ax.set_title("13 个场景：8 个提升、7 个明确，裁剪与组合链是弱点", fontsize=14,
             fontweight="bold", loc="left", pad=12)
fig.tight_layout()
save(fig, "chart_scene_delta.png")

# ---------- 3. scene x method heatmap ----------
pv = metrics[metrics.scene.isin(SCENE)].pivot(index="scene", columns="method", values="auc")
pv = pv[order]
pv = pv.loc[sorted(pv.index, key=lambda s: list(SCENE).index(s))]
fig, ax = plt.subplots(figsize=(7.0, 5.4))
data = pv.values.astype(float)
from matplotlib.colors import LinearSegmentedColormap
cmap = LinearSegmentedColormap.from_list("bluish", ["#F3F6FA", "#C9D9EC", "#7FA5CF", "#3B6FB6", "#173E6E"])
im = ax.imshow(data, cmap=cmap, aspect="auto", vmin=0.45, vmax=1.0)
ax.set_xticks(range(len(order)))
ax.set_xticklabels([L[m].replace(" ", "\n", 1) for m in order], fontsize=10)
ax.set_yticks(range(len(pv.index)))
ax.set_yticklabels([SCENE[s] for s in pv.index], fontsize=10.5)
for i in range(data.shape[0]):
    for j in range(data.shape[1]):
        v = data[i, j]
        ax.text(j, i, f"{v:.3f}", ha="center", va="center", fontsize=9.3,
                color="white" if v > 0.82 else "#1C2733",
                fontweight="bold" if j == 4 else "normal")
ax.axvline(3.5, color="#E4572E", lw=2.2)
ax.set_title("各场景 AUC 全景：融合在 8/13 个场景取得最高分", fontsize=13,
             fontweight="bold", loc="left", pad=12)
ax.grid(False)
fig.tight_layout()
save(fig, "chart_heatmap.png")

# ---------- 4. ROC panels ----------
def roc(scene, method):
    for r in mjson:
        if r["scene"] == scene and r["method"] == method:
            return np.array(r["roc_fpr"]), np.array(r["roc_tpr"]), r["auc"]
    return None
fig, axes = plt.subplots(1, 3, figsize=(11.8, 4.0))
for ax, scene in zip(axes, ["base_0", "base_9", "base_4"]):
    for m, ls in [("camprints", "-"), ("mwdcnn", (0, (5, 3))), ("fusion", "-")]:
        f, t, auc = roc(scene, m)
        step = max(1, len(f) // 900)
        ax.plot(f[::step], t[::step], ls=ls, color=C[m], lw=2.0 if m == "fusion" else 1.6,
                label=f"{L[m].split(' ')[0]} {auc:.3f}")
    ax.plot([0, 1], [0, 1], color="#B9C2CC", lw=1, ls=(0, (3, 3)))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.set_xlabel("FPR（误报率）", fontsize=10.5)
    ax.set_ylabel("TPR（检出率）", fontsize=10.5)
    ax.set_title({"base_0": "原图（无编辑）", "base_9": "中值滤波", "base_4": "裁剪 0.75 后缩放"}[scene],
                 fontsize=12.5, fontweight="bold", loc="left")
    ax.legend(loc="lower right", fontsize=9.5)
    ax.set_aspect("equal")
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
fig.suptitle("三种“性格”不同的场景：融合把两条互补曲线拼在一起", fontsize=14,
             fontweight="bold", x=0.01, ha="left", y=1.02)
fig.tight_layout(w_pad=2.6)
save(fig, "chart_roc.png")

# ---------- 5. refs ablation line ----------
refs = [1, 3, 5, 10, 15]
tab = {}
for n in refs:
    df = pd.read_csv(os.path.join(ROOT, f"runs/refs_{n}/metrics.csv"))
    tab[n] = df[df.scene == "ALL_POOLED"].set_index("method")
fig, ax = plt.subplots(figsize=(8.6, 4.7))
for m in ["camprints", "quality_weighted", "mwdcnn", "multiview", "fusion"]:
    vals = [tab[n].loc[m, "auc"] for n in refs]
    ax.plot(refs, vals, marker="o", ms=6, lw=2.6 if m == "fusion" else 1.8,
            color=C[m], label=L[m], zorder=5 if m == "fusion" else 3)
    ax.annotate(f"{vals[-1]:.3f}", (refs[-1], vals[-1]), xytext=(8, 0),
                textcoords="offset points", va="center", fontsize=10.5,
                color=C[m], fontweight="bold" if m == "fusion" else "normal")
f1 = tab[1].loc["fusion", "auc"]
c15 = tab[15].loc["camprints", "auc"]
ax.axhline(c15, color=C["camprints"], lw=1.1, ls=(0, (4, 3)), alpha=0.5)
ax.plot([1], [f1], marker="o", ms=11, mfc="none", mec=C["fusion"], mew=2.2, zorder=6)
ax.annotate("融合只用 1 张 = 0.740\n已高于基线用 15 张 = 0.735",
            xy=(1, f1), xytext=(3.0, 0.693), fontsize=11, color="#1C2733",
            arrowprops=dict(arrowstyle="-|>", color=C["fusion"], lw=1.4,
                            connectionstyle="arc3,rad=-0.25"))
ax.set_xticks(refs)
ax.set_xticklabels([f"{n} 张" for n in refs], fontsize=11)
ax.set_xlabel("每台相机的参考图数量（三场景子集：原图 / 裁剪 / 四操作）", fontsize=11)
ax.set_ylabel("Pooled AUC", fontsize=11)
ax.set_ylim(0.56, 0.83)
ax.set_xlim(0.2, 16.4)
ax.legend(loc="lower right", ncol=2, fontsize=10)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax.set_title("参考图越多越好，但收益递减；融合大幅抬高整条曲线", fontsize=14,
             fontweight="bold", loc="left", pad=12)
fig.tight_layout()
save(fig, "chart_refs.png")

# ---------- 6. refs per-scene small multiples ----------
fig, axes = plt.subplots(1, 3, figsize=(11.6, 3.3), sharey=False)
for ax, scene in zip(axes, ["base_0", "crop_0.5", "combo_1_2_3_4"]):
    for m in ["camprints", "fusion"]:
        vals = []
        for n in refs:
            df = pd.read_csv(os.path.join(ROOT, f"runs/refs_{n}/metrics.csv"))
            vals.append(df[(df.scene == scene) & (df.method == m)]["auc"].iloc[0])
        ax.plot(refs, vals, marker="o", ms=5, lw=2.4 if m == "fusion" else 1.8, color=C[m], label=L[m])
        ax.annotate(f"{vals[-1]:.3f}", (refs[-1], vals[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", fontsize=9.5, color=C[m])
    ax.set_xticks(refs)
    ax.set_xticklabels(["1", "3", "5", "10", "15"], fontsize=9.5)
    ax.set_title({"base_0": "原图：持续变好", "crop_0.5": "裁剪：5 张后停滞",
                  "combo_1_2_3_4": "四操作：几乎不动"}[scene], fontsize=11.5, fontweight="bold", loc="left")
    ax.set_xlim(0.2, 16.5)
    ax.grid(alpha=0.6)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
axes[0].set_ylabel("AUC", fontsize=10)
axes[0].legend(loc="lower right", fontsize=9)
fig.suptitle("参考图数量救不了几何编辑：分场景看增长质量", fontsize=13, fontweight="bold",
             x=0.01, ha="left", y=1.04)
fig.tight_layout(w_pad=2.2)
save(fig, "chart_refs_scene.png")

# ---------- 7. score distributions ----------
pred = pd.read_csv(os.path.join(ROOT, "runs/standard_clean_s42/test_predictions.csv"))
b0 = pred[pred.scene == "base_0"]
dist_same = -b0[(b0.method == "camprints") & (b0.same == 1)]["score"].values
dist_diff = -b0[(b0.method == "camprints") & (b0.same == 0)]["score"].values
fus_same = b0[(b0.method == "fusion") & (b0.same == 1)]["score"].values
fus_diff = b0[(b0.method == "fusion") & (b0.same == 0)]["score"].values
fig, axes = plt.subplots(1, 2, figsize=(11.6, 3.9))
ax = axes[0]
bins = np.linspace(0, 320, 60)
ax.hist(dist_same, bins=bins, alpha=0.65, color=C["camprints"], label="同源", density=True)
ax.hist(dist_diff, bins=bins, alpha=0.55, color="#E0A83C", label="异源", density=True)
ax.set_xlim(0, 320)
ax.set_xlabel("CAMPrints 平方距离（越小越支持同源）", fontsize=10.5)
ax.set_ylabel("密度", fontsize=10.5)
ax.legend(fontsize=10)
ax.set_title("① 原始距离：同源/异源有重叠 → 单看距离不够稳", fontsize=12.5, fontweight="bold", loc="left")
ax.annotate(f"中位数 {np.median(dist_same):.0f}", xy=(np.median(dist_same), ax.get_ylim()[1]*0.92),
            xytext=(np.median(dist_same)+40, ax.get_ylim()[1]*0.92), fontsize=9.5, color=C["camprints"],
            arrowprops=dict(arrowstyle="-", color=C["camprints"], lw=0.8))
ax.annotate(f"中位数 {np.median(dist_diff):.0f}", xy=(np.median(dist_diff), ax.get_ylim()[1]*0.80),
            xytext=(np.median(dist_diff)+40, ax.get_ylim()[1]*0.80), fontsize=9.5, color="#B8862B",
            arrowprops=dict(arrowstyle="-", color="#B8862B", lw=0.8))
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
ax = axes[1]
bins2 = np.linspace(-8, 30, 60)
ax.hist(fus_same, bins=bins2, alpha=0.65, color=C["fusion"], label="同源", density=True)
ax.hist(fus_diff, bins=bins2, alpha=0.55, color="#8A94A6", label="异源", density=True)
ax.axvline(1.261, color="#1C2733", lw=1.4, ls=(0, (4, 3)))
ax.text(1.261 + 0.4, ax.get_ylim()[1]*0.88, "校准阈值 1.26", fontsize=9.5)
ax.set_xlim(-8, 30)
ax.set_xlabel("融合判别分（越大越支持同源）", fontsize=10.5)
ax.set_ylabel("密度", fontsize=10.5)
ax.legend(fontsize=10, loc="upper right")
ax.set_title("② 融合分：同源整体被推到阈值右侧", fontsize=12.5, fontweight="bold", loc="left")
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
fig.suptitle("分数长什么样：原图场景（base_0）上的真实分布", fontsize=14, fontweight="bold",
             x=0.01, ha="left", y=1.03)
fig.tight_layout(w_pad=3.0)
save(fig, "chart_dist.png")

print("all data charts done")
