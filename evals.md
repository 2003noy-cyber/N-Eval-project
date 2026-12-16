# evals.md – the translation loop (Lesson 9)

## 1. Setup
- **Agents:** `translator-fr`, `translator-he`, `translator-en` (haiku), `judge` (sonnet). Every step is a separate `claude -p` call (no context leak).
- **Test set:** 4 texts on theatre & art (abstract, news item, idioms, factual text with names, numbers, a date and negations).
- **Noise grid:** none 0 · char 0.2/0.4 · word 0.2/0.4, seed 42, applied before the first translator only. 20 loops per version.

## 2. Results
| | Version A | Version B |
|---|---|---|
| Loops scored | 20 | 19 (1 blocked by the safety filter) |
| Mean judge score (1–5) | 1.95 | 2.11 |
| Mean cosine | 0.740 | 0.772 |
| Loops with meaning kept (judge) | 4/20 | 6/19 |
| Clean input only: judge / kept | 3.25 / 3 of 4 | 4.25 / 4 of 4 |

- **Graph** ([`results/noise-A.png`](results/noise-A.png)): word noise breaks the loop at 20% (judge 1/5 for every text). Character noise keeps cosine high (0.84 at 40%) while the judge falls to 1.75: fluent text, wrong facts.
- **Judging the judge** ([`results/confusion.md`](results/confusion.md)): judge agent vs. human accuracy 0.70; cosine ≥ 0.85 accuracy 0.30, precision 0 (all 4 of its passes were broken).
- **A/B** ([`results/ab.md`](results/ab.md)): judge score +0.105, p = 0.372, effect size 0.14. H0 not rejected; no proven improvement.

## 3. When does each metric "lie"?
- **Levenshtein:** rewards letter overlap. It preferred the reversed sentence R3 (0.76) over the correct rewording R1 (0.73), and gives only 0.73 to clean round trips that kept their meaning.
- **Cosine:** measures topic, not facts. `t2-char-0.4` scored 0.92 with a wrong date, duration, weekday and name. It also penalises correct idiomatic rewording (t3: 0.73–0.81 while meaning was kept).
- **LLM judge:** detects small errors but may rate them as minor ("This study" → "The studio" got 4/5, kept). Its strictness depends on the rubric, and it must be checked against a human. The human labels were not perfectly consistent either.

## 4. 10/90 audit
| calls | # calls | % tokens | cost $ | % cost |
|---|---|---|---|---|
| product: translators (A) | 60 | 39% | 0.161 | **8%** |
| testing: judge (A) | 20 | 12% | 0.880 | 44% |
| testing: version B re-run | 80 | 49% | 0.942 | 48% |

Testing took 92% of the cost. Each `claude -p` call carries about 24k input tokens of Claude Code context (mostly cached): the price of a clean context per step.

## 5. Limits
Only 4 texts; 19 A/B pairs; 10 human labels from one labeller (no kappa); one repeat (seed 42); cosine threshold not calibrated.

## 6. Next steps
- More texts, and a separate A/B test on **clean** input only, to test the hypothesis that B helps there (4.25 vs. 3.25 on 4 pairs).
- Stricter judge rubric: any wrong word in a sentence subject or a name = not preserved.
- At least 40 human labels from two labellers, with Cohen's kappa.
- Several seeds with error bars; calibrate the cosine threshold against FP/FN.
- Handle refusals in the orchestrator: detect a refusal at step 1 and stop the chain instead of translating it.
