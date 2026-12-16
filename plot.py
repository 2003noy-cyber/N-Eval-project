# /// script
# requires-python = ">=3.10"
# dependencies = ["matplotlib"]
# ///
"""Sensitivity graph (lesson 9, step 9): quality vs noise.

  uv run plot.py --version A   -> results/noise-A.png
Two panels (char noise, word noise); x = noise level, y = score 0-1;
lines: cosine_sim, levenshtein_sim, judge_score/5 (mean over texts).
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
METRICS = [("cosine_sim", "cosine_sim", 1.0, "#2a6fdb"),
           ("levenshtein_sim", "levenshtein_sim", 1.0, "#e07b39"),
           ("judge_score", "judge_score / 5", 5.0, "#2e9e5b")]


def load(version):
    with open(ROOT / "results" / f"{version}.csv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if not r.get("error") and r.get("judge_score")]


def means(rows, kind):
    """Mean per noise level; the clean condition (none, 0) is level 0 of both panels."""
    acc = defaultdict(lambda: defaultdict(list))
    for r in rows:
        lvl = float(r["level"])
        if r["noise"] == kind or r["noise"] == "none":
            for key, _, scale, _ in METRICS:
                acc[lvl][key].append(float(r[key]) / scale)
    levels = sorted(acc)
    return levels, {k: [sum(acc[l][k]) / len(acc[l][k]) for l in levels] for k, *_ in METRICS}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="A")
    a = ap.parse_args()
    rows = load(a.version)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for ax, kind in zip(axes, ["char", "word"]):
        levels, m = means(rows, kind)
        xs = [l * 100 for l in levels]
        for key, label, _, color in METRICS:
            ax.plot(xs, m[key], marker="o", lw=2, color=color, label=label)
        ax.set_title(f"{kind} noise")
        ax.set_xlabel("noise level (%)")
        ax.set_xticks([0, 20, 40])
        ax.set_ylim(0, 1.08)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("score (0-1)")
    axes[0].legend(loc="lower left")
    n_texts = len({r["text"] for r in rows})
    fig.suptitle(f"Translation loop EN>FR>HE>EN - version {a.version} - quality vs noise "
                 f"(mean of {n_texts} texts, seed 42)")
    fig.tight_layout()
    out = ROOT / "results" / f"noise-{a.version}.png"
    fig.savefig(out, dpi=150)
    print(f"saved {out.relative_to(ROOT)}")
    for kind in ("char", "word"):
        levels, m = means(rows, kind)
        print(kind, " | ".join(f"{int(l*100)}%: cos {m['cosine_sim'][i]:.2f} lev {m['levenshtein_sim'][i]:.2f} "
                               f"judge {m['judge_score'][i]:.2f}" for i, l in enumerate(levels)))


if __name__ == "__main__":
    main()
