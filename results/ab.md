# A/B test - translator prompts

H0: version B is not better than version A
pairs: 19 (4 texts x noise conditions), paired permutation test, 10,000 sign flips, seed 0, one-sided

| metric | mean A | mean B | diff (B-A) | p (one-sided) | effect size |
|---|---|---|---|---|---|
| judge_score | 2.000 | 2.105 | +0.105 | 0.3720 | 0.14 |
| cosine_sim | 0.781 | 0.772 | -0.009 | 0.7107 | -0.13 |

**Conclusion:** On the judge score we cannot reject H0 (p = 0.372): no proven improvement - which is not the same as 'B is worse'; on cosine the difference may be chance (p = 0.711).

Caveats: only 19 pairs (1 excluded because a run failed: t1-word-0.4), one repeat (seed 42), one judge model; p says nothing about the size of the improvement - read it with the effect size.
