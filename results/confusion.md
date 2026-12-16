# Confusion matrices - judge vs human (version A)

10 blind human labels. Positive = meaning kept.

| judge | TP | FP | FN | TN | accuracy | precision | recall |
|---|---|---|---|---|---|---|---|
| judge agent | 2 | 2 | 1 | 5 | 0.70 | 0.50 | 0.67 |
| cosine >= 0.85 | 0 | 4 | 3 | 3 | 0.30 | 0.00 | 0.00 |

## Row by row

| id | human | judge agent | judge score | cosine |
|---|---|---|---|---|
| t1-none-0.0 | broken | kept | 4 | 0.98 |
| t3-char-0.2 | kept | kept | 4 | 0.81 |
| t1-char-0.4 | broken | broken | 2 | 0.85 |
| t4-none-0.0 | broken | kept | 4 | 0.96 |
| t3-none-0.0 | kept | kept | 3 | 0.73 |
| t3-word-0.2 | broken | broken | 1 | 0.72 |
| t2-char-0.4 | broken | broken | 1 | 0.92 |
| t4-char-0.2 | kept | broken | 2 | 0.79 |
| t3-char-0.4 | broken | broken | 2 | 0.75 |
| t4-word-0.4 | broken | broken | 1 | 0.66 |

## Disagreements with the human

- **judge agent** - FP (passed a broken output): ['t1-none-0.0', 't4-none-0.0']; FN (false alarm): ['t4-char-0.2']
- **cosine >= 0.85** - FP (passed a broken output): ['t1-none-0.0', 't1-char-0.4', 't4-none-0.0', 't2-char-0.4']; FN (false alarm): ['t3-char-0.2', 't3-none-0.0', 't4-char-0.2']

Agrees more with the human (accuracy): **judge agent**.
