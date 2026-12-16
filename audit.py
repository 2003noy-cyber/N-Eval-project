# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""10/90 audit (lesson 9, step 12): product calls vs testing calls.

Product = the translator calls of version A (what the "product" needs).
Testing = the judge calls of A + every call of version B (re-run for the A/B test).
Reads results/A.csv and results/B.csv and prints a Markdown table.

  uv run audit.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(v):
    p = ROOT / "results" / f"{v}.csv"
    if not p.exists():
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def s(rows, col, cast=float):
    return sum(cast(r.get(col) or 0) for r in rows)


def main():
    A, B = load("A"), load("B")
    groups = {
        "product: translators (A)": (s(A, "translator_tokens", int), s(A, "translator_cost_usd"), 3 * len(A)),
        "testing: judge (A)": (s(A, "judge_tokens", int), s(A, "judge_cost_usd"), len(A)),
        "testing: version B re-run (translators + judge)": (
            s(B, "translator_tokens", int) + s(B, "judge_tokens", int),
            s(B, "translator_cost_usd") + s(B, "judge_cost_usd"), 4 * len(B)),
    }
    tot_tok = sum(g[0] for g in groups.values()) or 1
    tot_cost = sum(g[1] for g in groups.values()) or 1
    print("| calls | # calls | tokens | % tokens | cost $ | % cost |")
    print("|---|---|---|---|---|---|")
    for k, (tok, cost, n) in groups.items():
        print(f"| {k} | {n} | {tok:,} | {100*tok/tot_tok:.0f}% | {cost:.3f} | {100*cost/tot_cost:.0f}% |")
    prod_tok, prod_cost, _ = groups["product: translators (A)"]
    print(f"\nproduct share: {100*prod_tok/tot_tok:.0f}% of tokens, {100*prod_cost/tot_cost:.0f}% of cost; "
          f"testing share: {100*(1-prod_tok/tot_tok):.0f}% of tokens, {100*(1-prod_cost/tot_cost):.0f}% of cost")


if __name__ == "__main__":
    main()
