# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Blind labelling sheet (lesson 9, step 10, prompt 1).

Picks 10 loops of version A (seed 1, at least 4 from 40% noise) and writes
results/human.csv with: id, original, final, human_kept (empty).
NO score or judge column - you label blind: yes = meaning kept, no = broken.

  uv run make_human_sheet.py
"""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    recs = {}
    with open(ROOT / "runs" / "log-A.jsonl", encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if "final" in r and not r.get("error"):
                recs[r["id"]] = r
    rng = random.Random(1)
    heavy = sorted(i for i, r in recs.items() if float(r["level"]) == 0.4)
    other = sorted(i for i in recs if i not in heavy)
    pick = rng.sample(heavy, min(4, len(heavy)))
    pick += rng.sample(other, min(10 - len(pick), len(other)))
    rng.shuffle(pick)
    out = ROOT / "results" / "human.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig opens cleanly in Excel
        w = csv.writer(f)
        w.writerow(["id", "original", "final", "human_kept"])
        for i in pick:
            w.writerow([i, recs[i]["original"], recs[i]["final"], ""])
    print(f"saved {out.relative_to(ROOT)} with {len(pick)} rows - fill human_kept with yes/no")


if __name__ == "__main__":
    main()
