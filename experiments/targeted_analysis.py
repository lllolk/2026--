"""Summarize fusion weaknesses and reference-count ablations.

This tool only reads completed experiment outputs. It never runs inference or
changes an existing run directory.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def f(row, key):
    try:
        return float(row[key])
    except (KeyError, TypeError, ValueError):
        return None


def scene_report(rows):
    methods = {"camprints", "quality_weighted", "multiview", "fusion"}
    grouped = {}
    for r in rows:
        if r.get("scene") == "ALL_POOLED" or r.get("method") not in methods:
            continue
        grouped.setdefault(r["scene"], {})[r["method"]] = f(r, "auc")
    out = []
    for scene, values in grouped.items():
        base = values.get("camprints")
        fusion = values.get("fusion")
        if base is None or fusion is None:
            continue
        out.append({
            "scene": scene,
            "camprints_auc": base,
            "quality_delta": None if values.get("quality_weighted") is None else values["quality_weighted"] - base,
            "multiview_delta": None if values.get("multiview") is None else values["multiview"] - base,
            "fusion_delta": fusion - base,
            "fusion_auc": fusion,
        })
    return sorted(out, key=lambda x: x["fusion_delta"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run", type=Path, required=True)
    p.add_argument("--comparison", type=Path)
    p.add_argument("--refs-runs", type=Path, nargs="*", default=[])
    p.add_argument("--out", type=Path)
    a = p.parse_args()
    rows = read_csv(a.run / "metrics.csv")
    report = {"run": str(a.run), "fusion_scene_report": scene_report(rows)}
    if a.comparison and (a.comparison / "paired_ablation.json").exists():
        report["paired_ablation"] = json.loads((a.comparison / "paired_ablation.json").read_text(encoding="utf-8"))
    ref_summary = []
    for run in a.refs_runs:
        path = run / "metrics.csv"
        if not path.exists():
            continue
        vals = [r for r in read_csv(path) if r.get("scene") == "ALL_POOLED"]
        ref_summary.append({"run": str(run), "metrics": vals})
    report["reference_count_summary"] = ref_summary
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
