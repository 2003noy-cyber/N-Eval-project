# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy"]
# ///
"""A/B test (lesson 9, step 11, prompt 2).

Pairs results/A.csv and results/B.csv by (text, noise, level).
H0: B is not better than A. Paired permutation test (10,000 random sign
flips, seed 0, one-sided p) on judge_score and on cosine_sim.
Reports mean A, mean B, mean diff, p, effect size (mean diff / sd diff).

  uv run ab_test.py   -> results/ab.md
"""
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
N_PERM, SEED = 10_000, 0


def load(v):
    with open(ROOT / "results" / f"{v}.csv", encoding="utf-8") as f:
        return {(r["text"], r["noise"], r["level"]): r for r in csv.DictReader(f)
                if not r.get("error") and r.get("judge_score")}


def load_all(v):
    with open(ROOT / "results" / f"{v}.csv", encoding="utf-8") as f:
        return {(r["text"], r["noise"], r["level"]): r for r in csv.DictReader(f)}


def perm_test(a, b, rng):
    d = b - a
    obs = d.mean()
    signs = rng.choice([-1.0, 1.0], size=(N_PERM, len(d)))
    null = (signs * d).mean(axis=1)
    p = (np.sum(null >= obs) + 1) / (N_PERM + 1)
    sd = d.std(ddof=1)
    eff = obs / sd if sd > 0 else float("nan")
    return obs, p, eff


def main():
    A, B = load("A"), load("B")
    keys = sorted(set(A) & set(B))
    n_texts = len({k[0] for k in keys})
    lines = ["# A/B test - translator prompts", "",
             "H0: version B is not better than version A",
             f"pairs: {len(keys)} ({n_texts} texts x noise conditions), "
             f"paired permutation test, {N_PERM:,} sign flips, seed {SEED}, one-sided", "",
             "| metric | mean A | mean B | diff (B-A) | p (one-sided) | effect size |",
             "|---|---|---|---|---|---|"]
    rng = np.random.default_rng(SEED)
    out = {}
    for m in ("judge_score", "cosine_sim"):
        a = np.array([float(A[k][m]) for k in keys])
        b = np.array([float(B[k][m]) for k in keys])
        diff, p, eff = perm_test(a, b, rng)
        out[m] = (diff, p)
        lines.append(f"| {m} | {a.mean():.3f} | {b.mean():.3f} | {diff:+.3f} | {p:.4f} | {eff:.2f} |")
    pj, pc = out["judge_score"][1], out["cosine_sim"][1]
    if pj < 0.05:
        concl = f"On the judge score we reject H0 (p = {pj:.3f} < 0.05): B is better than A on this test set"
    else:
        concl = f"On the judge score we cannot reject H0 (p = {pj:.3f}): no proven improvement - which is not the same as 'B is worse'"
    concl += (f"; on cosine the difference {'is also significant' if pc < 0.05 else 'may be chance'} (p = {pc:.3f}).")
    all_keys = set(load_all("A")) | set(load_all("B"))
    dropped = sorted("-".join(k) for k in all_keys - set(keys))
    lines += ["", f"**Conclusion:** {concl}", "",
              f"Caveats: only {len(keys)} pairs" + (f" ({len(dropped)} excluded because a run failed: {', '.join(dropped)})" if dropped else "")
              + ", one repeat (seed 42), one judge model; p says nothing about "
              "the size of the improvement - read it with the effect size."]
    (ROOT / "results" / "ab.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\nsaved results/ab.md")


if __name__ == "__main__":
    main()
