# evals.md – the translation loop (Lesson 9)

> 🔄 Draft. Numbers will be filled in from `results/` after the run.

## 1. Setup
- **Agents:** `translator-fr`, `translator-he`, `translator-en` (haiku), `judge` (sonnet). Every step is a separate `claude -p` call.
- **Test set:** 4 texts on theatre & art (abstract, news item, idioms, factual text with names, numbers, a date and negations).
- **Noise grid:** none 0 · char 0.2/0.4 · word 0.2/0.4, seed 42. 20 loops per version.

## 2. Results
| | Version A | Version B |
|---|---|---|
| Mean judge score (1–5) | … | … |
| Mean cosine | … | … |
| Loops with meaning kept (per judge) | …/20 | …/20 |

- Graph: [`results/noise-A.png`](results/noise-A.png)
- Confusion matrices: [`results/confusion.md`](results/confusion.md)
- A/B test: [`results/ab.md`](results/ab.md)

## 3. When does each metric "lie"?
- **Levenshtein:** rewards letter overlap. A wrong translation that stays close in spelling scores high; a correct rewording scores low.
- **Cosine:** "ignores" small changes that flip the meaning, such as one negation, a number or a name. Its threshold depends on the embedding model.
- **LLM judge:** can be inconsistently lenient or strict, and is prone to position, length and self-preference biases. It must be checked against a human.

## 4. 10/90 audit
… (output of `uv run audit.py`)

## 5. Limits
Only 4 texts, 10 human labels, 1 repeat.

## 6. Next steps
More texts and at least 40 human labels; several seeds with error bars; calibrate the cosine threshold against FP/FN; inter-annotator agreement (Cohen's kappa); another one-change A/B test, e.g. haiku vs. sonnet as the judge.
