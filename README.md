# Lesson 9 – How Do We Know an Agent Is Good? Evals with a Three-Translator Loop

**Course:** Vibe Coding & AI Agents – Dr. Yoram Segal  
**Assignment:** L09 – class exercise (Part B), built on the theory in Part A  
**Text domain:** Theatre & Art  
**Repository:** https://github.com/2003noy-cyber/Eval-poject

> **In one line:** I built an EN → FR → HE → EN translation loop out of three isolated sub-agents, injected controlled noise at the input, and scored the output with three "judges": letter distance, meaning similarity and an LLM judge with a rubric. Then I judged the judge against blind human labels, and used an A/B test to check whether a better prompt really helps.

---

## Table of contents

1. [Project structure](#1-project-structure)
2. [Theory in brief](#2-theory-in-brief)
3. [Architecture: development vs. quality control](#3-architecture-development-vs-quality-control)
4. [Test set](#4-test-set)
5. [Checkpoints ✓ – screenshots, explanations and analysis](#5-checkpoints---screenshots-explanations-and-analysis)
6. [10/90 audit](#6-1090-audit)
7. [Insights](#7-insights)
8. [Limitations](#8-limitations)
9. [How to run](#9-how-to-run)

---

## 1. Project structure

```
.
├── .claude/agents/          translator-fr.md · translator-he.md · translator-en.md · judge.md
├── versions/
│   ├── A/                   one-line prompt per translator (version A)
│   ├── B/                   role + task + format + step-by-step thinking (version B)
│   └── judge.md             the judge prompt (shared by both versions)
├── texts/                   t1..t4 – the test set
├── noise.py                 character noise / word noise with a fixed seed
├── judge_tools.py           Levenshtein + cosine (paraphrase-multilingual-MiniLM-L12-v2)
├── run_loop.py              orchestrator: 4 texts × 5 noise conditions = 20 loops, every call a separate claude -p
├── plot.py                  quality-vs-noise graph
├── make_human_sheet.py      blind labelling sheet (10 rows)
├── confusion.py             confusion matrices: judge vs human, cosine vs human
├── ab_test.py               paired permutation test, null hypothesis, p-value, effect size
├── audit.py                 10/90 audit: tokens and cost of product vs testing
├── runs/                    t1-loop.md · log-A.jsonl · log-B.jsonl  (every intermediate text)
├── results/                 A.csv · B.csv · noise-A.png · human.csv · confusion.md/.png · ab.md
├── screenshots/             checkpoint screenshots
├── evals.md                 short write-up: what was shown and what was not
└── RUN_GUIDE.md             step-by-step run guide
```

## 2. Theory in brief

| Idea | What it means in this project |
|---|---|
| **A language model is a statistical model.** The same input does not guarantee the same output (temperature, sampling). | One run proves nothing. We run on a test set and measure. |
| **Four silent errors:** a changed name, a lost negation, a changed number, an invented source (hallucination). | Text t4 is built to catch exactly these, and the judge's rubric asks about each one. |
| **Reduce and measure.** "It works for me" is a story; "87% ±7% on 100 texts" is a measurement. | Every result is reported with its n and its limitations. |
| **The 10/90 rule.** Building the product is 10% of the work; 90% is testing. | The product here is 3 prompt files. Everything else is measurement infrastructure. See the [10/90 audit](#6-1090-audit). |
| **Whoever wrote it does not check it.** | The translators (development) and the judge (QA) run in separate context windows. The judge sees only the original and the final text. |
| **Context leak.** | When all steps share one conversation, the last translator "sees" the original and the score is inflated. Tested in step 4. |
| **Eval = test set + reference answer + metric + baseline + repeats.** | The round-trip loop solves the "answer key" problem: the English original is the reference. |
| **The choice of metric decides the verdict.** | Levenshtein, cosine and the LLM judge disagree, so we also judge the judge against a human. |
| **A number without a comparison proves nothing.** | A/B test: one change, same texts, same seed, null hypothesis and p-value. |

## 3. Architecture: development vs. quality control

```
            noise.py (seed 42, only before the first translator)
                 │
 texts/tN ──► [translator-fr] ──► [translator-he] ──► [translator-en] ──► FINAL
  ORIGINAL       haiku              haiku               haiku              │
     │           ◄──────── development team: each in its own context window ──►│
     │                                                                     ▼
     └──────────────────────────────► [judge] ◄── judge_tools.py (Levenshtein, cosine)
                                       sonnet, "in a separate room": sees only ORIGINAL and FINAL
                                          │
                                          ▼
                              results/A.csv + runs/log-A.jsonl
```

**Design decisions and why:**
- **Every step is a separate `claude -p` call** (in `run_loop.py`). No translator sees the original or the other steps, so the score is not inflated by a context leak.
- **Noise enters only before the first translator, but the judge compares against the clean original.** This measures robustness: does the loop recover from a damaged input and keep the meaning?
- **The judge is stronger than the translators** (sonnet vs. haiku), to reduce self-preference bias.
- **The judge gets a closed rubric** (yes/no for names, numbers, negation, inventions) and not just the cosine score. One lost "not" breaks the meaning even when cosine is high.
- **Everything is logged:** every intermediate text, every call, tokens and cost, in `runs/log-<V>.jsonl`. Any loop can be replayed to see exactly where the "broken telephone" broke.

## 4. Test set

| File | Genre | Words | Hard cases |
|---|---|---|---|
| `t1` | academic abstract (audience proximity and empathy in theatre) | 81 | 214 participants, p < .05, "did not predict" |
| `t2` | news item (a theatre reopens) | 70 | Dr. Maya Orlev, 14 March 2027, 420 / 310, 3,000 |
| `t3` | informal, idiom-rich paragraph (opening night) | 78 | on pins and needles, knocked it out of the park, didn't bat an eyelid, break a leg |
| `t4` | factual text (a bronze sculpture) | 79 | Lior Ben-Ami, Dana Shefer, 2019, 26, 1,850, 5 June 2020, "did not", "never" |

All names are fictitious; the texts contain no real private data.

**Noise grid:** `none 0` · `char 0.2` · `char 0.4` · `word 0.2` · `word 0.4`, seed = 42. In total 4 × 5 = **20 loops** per version.

---

## 5. Checkpoints ✓ – screenshots, explanations and analysis

### ✓ Step 4 – first loop through the three sub-agents, and the context-leak experiment

**What I did:** I ran t1 through a "blind" loop: three separate `Agent(translator-…)` calls, each translator receiving only its predecessor's output. Then I asked the main agent to translate the Hebrew back into English itself, **in the same conversation**, where the original was already in the context window. All versions are saved in [`runs/t1-loop.md`](runs/t1-loop.md).

![Blind loop – three sub-agent calls](screenshots/step04-blind-loop.png)

![Same session – both finals compared to the original](screenshots/step04-same-session.png)

**Analysis:**
> 🔄 *To be filled in from your result: how many differences the blind version had, and how many the same-session version had.*

**Explanation:** In the same-session version the model had "seen" the English original in its context window, so it is not really translating from Hebrew. It partly or fully reconstructs what it already saw. A high score here measures **the agent's memory**, not translation quality. This is a context leak, and it is why `run_loop.py` runs every step as a separate `claude -p` call with a clean context window.

---

### ✓ Step 6 – `judge_tools.py`: letter distance vs. meaning distance

**What I did:** I implemented the judge's two numeric metrics and tested them on the booklet example:

- `ORIG` = *Dr. Cohen did not approve the budget for 2025, because the report arrived late.*
- `R1` = a rewording, **meaning kept**
- `R3` = *Dr. **Kahn** approved the budget…, **although**…* (name changed, negation lost, **meaning reversed**)

![judge_tools.py – the table](screenshots/step06-judge-tools.png)

**The metrics:**
- **Levenshtein similarity** = `1 − distance / max(len)`. It counts how many single-letter substitutions, deletions or insertions turn one text into the other. Fast and transparent, but it **counts letters, not meaning.**
- **Cosine similarity:** each sentence becomes a 384-dimensional vector (embedding model `paraphrase-multilingual-MiniLM-L12-v2`), and we measure the angle between the vectors. A small angle means similar meaning.
- **Cosine distance** = `1 − cosine_sim`, the "distance" in meaning space: 0 means the same direction, and the larger it is, the further apart the meanings.

**Analysis:**
> 🔄 *To be filled in from your numbers. Expected per the booklet: Levenshtein gives the wrong R3 (≈0.76) more than the correct R1 (≈0.73), because R3 keeps more identical letter runs. Cosine ranks them correctly (≈0.98 vs. ≈0.68).*

**Conclusion:** A letter metric "prefers" a wrong translation that looks similar. Cosine ranks correctly, but it is a continuous number: deciding "broken / not broken" needs a threshold, and even then a single lost negation can pass it. That is why there is a third judge with a rubric.

---

### ✓ Step 9 – the graph: where does the agent break?

**What I did:** I ran `run_loop.py --version A` (20 loops, 80 calls) and plotted a sensitivity analysis from `results/A.csv`. The x-axis is the noise level, the y-axis is the score (0–1), with one line per metric: cosine, Levenshtein and judge score / 5. Each point is the mean over the four texts.

![Orchestrator run](screenshots/step08-run-loop.png)

![Quality vs. noise – version A](results/noise-A.png)

**Analysis:**
> 🔄 *To be filled in from your graph:*
> - *Which noise hurts more, character or word, and from which level.*
> - *At which noise level the judge starts saying "no" while cosine is still high.*
> - *Where the three metrics disagree, with an example from `runs/log-A.jsonl` of a 40% word-noise loop: where exactly the "telephone" broke.*

**Note:** With four texts and a single repeat, the graph is "jumpy". Each point is the mean of just four numbers (see [Limitations](#8-limitations)).

---

### ✓ Step 10 – judging the judge: confusion matrix vs. human labels

**What I did:** I picked 10 loops (seed 1, at least 4 of them at 40% noise) and labelled them **blind**, without seeing any score: yes if the meaning was kept, no if it broke. Then I compared two "judges" against my labels: the judge agent (`meaning_preserved`) and the rule `cosine ≥ 0.85`.

![The blind labelling sheet](screenshots/step10-labels.png)

![Confusion matrices](results/confusion.png)

📄 Full table: [`results/confusion.md`](results/confusion.md)

**What FP means here:** the positive class is "meaning kept". So a **FP** means the judge said "kept" when the meaning actually broke. This is a **silent error**, and the most dangerous one: a wrong translation reaches the customer stamped "passed QA". A **FN** is a false alarm. It wastes work but is not dangerous.

**Analysis:**
> 🔄 *To be filled in from your results: TP/FP/FN/TN, accuracy, precision and recall for each judge; which one agrees more with the human; and at least one case where cosine was high but the meaning was broken (e.g. a lost negation or a changed number).*

**Caveat:** Ten labels demonstrate the method; they prove nothing. The 95% error band around an agreement rate with n=10 is about ±23%.

---

### ✓ Step 11 – version B, the A/B test and the null hypothesis

**What I did:** I changed **only the translator prompts**. Version A is a single line. Version B adds a role, a task and a format, plus step-by-step thinking: first silently list every name, number, date and negation; after translating, check that each one survived. I ran B on **exactly the same 20 conditions**: same texts, same noise levels, same seed, same judge.

![A/B test](screenshots/step11-ab.png)

📄 Full result: [`results/ab.md`](results/ab.md)

**Method:**
- **H0:** version B is not better than version A; any observed difference is chance.
- **Paired permutation test:** for each pair (same text, same noise condition) compute the difference B−A. If H0 is true, the labels A and B are arbitrary, so the sign of each difference may be flipped at random. Doing this 10,000 times (seed 0) gives the distribution of differences that "chance alone produces".
- **p-value (one-sided):** the share of chance differences that are at least as large as the observed one. If p < 0.05, reject H0.
- **Effect size:** mean difference / standard deviation of the differences. p says whether there is an improvement; the effect size says how big it is.

**Analysis:**
> 🔄 *To be filled in from your result. One conclusion sentence: "we reject H0 (p = …)" or "no improvement was shown (p = …)". If no improvement was shown, that does **not** mean B is worse; more texts may be needed.*

---

## 6. 10/90 audit

From `audit.py` (based on `results/A.csv` and `results/B.csv`):

> 🔄 *Paste the table from `uv run audit.py` here: tokens and cost of product calls (the translators) vs. testing calls (the judge and the version B re-run).*

**Interpretation:** The product itself is three prompt files, about 10 lines. Everything else is testing infrastructure: test set, noise, three metrics, judge, logs, graph, human labels and a statistical test. In cost too, most tokens go to testing, not to the "product".

## 7. Insights

> 🔄 *To be completed after the run, based on the actual findings. Outline:*

1. **"It works for me" is not a measurement.** One run of t1 looks fine; only 20 loops with noise show where the agent breaks.
2. **The choice of metric decides the verdict.** Levenshtein preferred the wrong translation. Cosine ranked correctly but depends on a threshold. The rubric judge catches a lost negation.
3. **The judge must be judged too.** Without human labels we cannot know whether the LLM judge "lies", or in which direction (FP or FN).
4. **Context isolation is a precondition for fair measurement.** A context leak inflates the score without any real improvement.
5. **One change at a time, plus a statistical test.** A difference in means alone may be luck.

## 8. Limitations

- **Only 4 texts**: each noise level is the mean of 4 points. A demonstration of the method, not a general result.
- **10 human labels** from a single labeller, with no inter-annotator agreement (Cohen's kappa).
- **One repeat** (seed 42). The run-to-run variance of the model itself was not measured.
- **The 0.85 cosine threshold** comes from the booklet and was not calibrated on this data. It depends on the embedding model.
- **The LLM judge** is exposed to known biases: position, length, self-preference. They were reduced with a closed rubric and a different model from the translators, but not tested separately.

## 9. How to run

Full step-by-step guide with the PowerShell 7 commands: **[RUN_GUIDE.md](RUN_GUIDE.md)**

```powershell
cd C:\biu09\Eval
uv run noise.py texts\t4.txt --demo
uv run judge_tools.py --demo
uv run run_loop.py --version A
uv run plot.py --version A
uv run make_human_sheet.py      # fill yes/no in results\human.csv
uv run confusion.py
uv run run_loop.py --version B
uv run ab_test.py
uv run audit.py
```

**Reproducibility:** the noise seed is fixed (42), as are the labelling sample seed (1) and the permutation-test seed (0). Prompts are stored in `versions/`. Every intermediate text is logged in `runs/log-*.jsonl`.
