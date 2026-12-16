# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Judging the judge (lesson 9, step 10, prompt 2).

Joins results/human.csv with results/A.csv by id. Positive = meaning kept.
Two confusion matrices vs the human label:
  (1) judge agent  : meaning_preserved
  (2) cosine >= 0.85
Writes results/confusion.md and results/confusion.png.

  uv run confusion.py [--threshold 0.85]
"""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
YES = {"yes", "y", "1", "true", "כן", "v"}


def stats(pairs):
    tp = sum(1 for h, p in pairs if h and p)
    fp = sum(1 for h, p in pairs if not h and p)
    fn = sum(1 for h, p in pairs if h and not p)
    tn = sum(1 for h, p in pairs if not h and not p)
    n = tp + fp + fn + tn
    acc = (tp + tn) / n if n else 0
    prec = tp / (tp + fp) if tp + fp else float("nan")
    rec = tp / (tp + fn) if tp + fn else float("nan")
    return dict(TP=tp, FP=fp, FN=fn, TN=tn, acc=acc, prec=prec, rec=rec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=0.85)
    a = ap.parse_args()
    with open(ROOT / "results" / "human.csv", encoding="utf-8-sig") as f:
        human = {r["id"]: r for r in csv.DictReader(f)}
    with open(ROOT / "results" / "A.csv", encoding="utf-8") as f:
        auto = {r["id"]: r for r in csv.DictReader(f)}
    missing = [i for i, r in human.items() if not r["human_kept"].strip()]
    if missing:
        raise SystemExit(f"fill human_kept (yes/no) first - empty for: {missing}")
    rows = []
    for i, h in human.items():
        r = auto[i]
        rows.append(dict(id=i, human=h["human_kept"].strip().lower() in YES,
                         judge=r["meaning_preserved"].strip().lower() == "true",
                         cosine=float(r["cosine_sim"]), score=r["judge_score"]))
    judges = {"judge agent": [(r["human"], r["judge"]) for r in rows],
              f"cosine >= {a.threshold}": [(r["human"], r["cosine"] >= a.threshold) for r in rows]}
    res = {k: stats(v) for k, v in judges.items()}

    lines = ["# Confusion matrices - judge vs human (version A)", "",
             f"{len(rows)} blind human labels. Positive = meaning kept.", "",
             "| judge | TP | FP | FN | TN | accuracy | precision | recall |",
             "|---|---|---|---|---|---|---|---|"]
    for k, s in res.items():
        lines.append(f"| {k} | {s['TP']} | {s['FP']} | {s['FN']} | {s['TN']} | {s['acc']:.2f} | "
                     f"{s['prec']:.2f} | {s['rec']:.2f} |")
    lines += ["", "## Row by row", "", "| id | human | judge agent | judge score | cosine |", "|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['id']} | {'kept' if r['human'] else 'broken'} | "
                     f"{'kept' if r['judge'] else 'broken'} | {r['score']} | {r['cosine']:.2f} |")
    lines += ["", "## Disagreements with the human", ""]
    for k, pairs in judges.items():
        fps = [rows[j]["id"] for j, (h, p) in enumerate(pairs) if p and not h]
        fns = [rows[j]["id"] for j, (h, p) in enumerate(pairs) if h and not p]
        lines.append(f"- **{k}** - FP (passed a broken output): {fps or 'none'}; "
                     f"FN (false alarm): {fns or 'none'}")
    best = max(res, key=lambda k: res[k]["acc"])
    lines += ["", f"Agrees more with the human (accuracy): **{best}**."]
    (ROOT / "results" / "confusion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, (k, s) in zip(axes, res.items()):
        m = [[s["TP"], s["FN"]], [s["FP"], s["TN"]]]
        ax.imshow([[1, 0], [0, 1]], cmap="Greens", alpha=0.25, vmin=0, vmax=1)
        for (y, x), lab in zip([(0, 0), (0, 1), (1, 0), (1, 1)], ["TP", "FN", "FP", "TN"]):
            ax.text(x, y, f"{lab}\n{m[y][x]}", ha="center", va="center", fontsize=14,
                    color="#b3261e" if lab == "FP" else "black")
        ax.set_xticks([0, 1], ["judge: kept", "judge: broken"])
        ax.set_yticks([0, 1], ["human: kept", "human: broken"])
        ax.set_title(f"{k}\nacc {s['acc']:.2f}  prec {s['prec']:.2f}  rec {s['rec']:.2f}")
    fig.tight_layout()
    fig.savefig(ROOT / "results" / "confusion.png", dpi=150)
    print("\n".join(lines[:8]))
    print("saved results/confusion.md + results/confusion.png")


if __name__ == "__main__":
    main()
