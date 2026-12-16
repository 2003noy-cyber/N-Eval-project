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

### Step 3 – the three translator sub-agents

Each translator is a Markdown file in `.claude/agents/` with YAML front matter (`name`, `description`, `tools: Read`, `model: haiku`) and a one-line body (version A). Claude Code lists the four project sub-agents:

![The project sub-agents](screenshots/step03-agents.png)

---

### ✓ Step 4 – first loop through the three sub-agents, and the context-leak experiment

**What I did:** I ran t1 through a "blind" loop: three separate `Agent(translator-…)` calls, each translator receiving only its predecessor's output. Then I asked the main agent to translate the Hebrew back into English itself, **in the same conversation**, where the original was already in the context window. All versions are saved in [`runs/t1-loop.md`](runs/t1-loop.md).

![Blind loop – three sub-agent calls](screenshots/step04-blind-loop.png)

![Same session – both finals compared to the original (1/2)](screenshots/step04-same-session-01.png)

![Same session – both finals compared to the original (2/2)](screenshots/step04-same-session-02.png)

**Result** (from `runs/t1-loop.md`): both finals keep every number (214, six, three, p < .05) and the negation ("did not predict"). The difference is in *which words* each version chose when it had a choice:

| original | blind final (separate sub-agents) | same-session final |
|---|---|---|
| theatre | theater | **theatre** |
| three **metres** | three meters | three **metres** |
| intimate staging **intensifies** | amplifies | **intensifies** |
| black-box and proscenium **venues** | black-box theaters, venues in the Italian style | black-box **venues**, Italian-style **venues** |
| surveyed / recall | interviewed / memory | interviewed / memory |

**Analysis:** The Hebrew text carries no information about British vs. American spelling, and Hebrew has one verb for "intensifies/amplifies". Yet the same-session translation returned to the original's exact choices four times: *theatre*, *metres*, *intensifies*, *venues*. The blind translator, which never saw the original, chose differently each time. The only way to "know" these choices is to have seen the original, so this is the leak, even though it is partial: where the Hebrew forced a change ("interviewed", "memory"), both versions agree. The leak does not show up as a copy-paste; it shows up as a translation that is *slightly too good*. That is exactly why it is dangerous: the score goes up, and nothing in the output looks suspicious.

**Explanation:** In the same-session version the model had "seen" the English original in its context window, so it is not really translating from Hebrew. It partly or fully reconstructs what it already saw. A high score here measures **the agent's memory**, not translation quality. This is a context leak, and it is why `run_loop.py` runs every step as a separate `claude -p` call with a clean context window.

---

### Step 5 – `noise.py`: controlled noise with a fixed seed

Character noise (a fraction of letters replaced by a keyboard neighbour, deleted or swapped) and word noise (a fraction of words replaced by unrelated words such as *banana* or *violin*), on t4 at 20% and 40%. Running the same command twice with seed 42 gives identical output, and a different seed gives a different output. This is what makes every loop reproducible: version A and version B were tested on exactly the same corrupted inputs.

![noise.py demo (1/2)](screenshots/step05-noise-01.png)

![noise.py – same seed, same output (2/2)](screenshots/step05-noise-02.png)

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

**Results:**

| pair | Levenshtein sim | cosine sim | cosine dist | meaning |
|---|---|---|---|---|
| ORIG vs R1 | 0.73 | **0.98** | 0.02 | kept ✅ |
| ORIG vs R3 | **0.76** | 0.68 | 0.32 | reversed ❌ |

**Analysis:**
- **Levenshtein gets the order wrong.** It scores the wrong translation R3 *higher* (0.76) than the correct R1 (0.73). R3 keeps the original word order and wording almost letter for letter ("the budget for 2025", "arrived late"). Only "Cohen→Kahn", "did not approve→approved" and "because→although" change, and those are few letters. R1 rewords the sentence ("the 2025 budget", "came late"), so it costs more edits even though its meaning is identical.
- **Cosine ranks correctly, with a wide gap.** R1 is almost the same point in meaning space (0.98, distance 0.02), while R3 drops to 0.68 (distance 0.32). The model's distance from the original grew **16×**, while the letter metric moved by only 0.03, and in the wrong direction.
- **Cosine still does not decide by itself.** 0.68 is not near 0: on its own, a cosine score does not say "broken". With a threshold of 0.85 R3 would fail, but a translation that loses *only* the "not" and keeps the name would land much closer to the threshold. That is why the judge also gets a rubric that asks explicitly about names and negations.

**Conclusion:** A letter metric "prefers" a wrong translation that looks similar. Cosine ranks correctly, but it is a continuous number: deciding "broken / not broken" needs a threshold, and even then a single lost negation can pass it. That is why there is a third judge with a rubric.

---

### Step 7 – the judge agent (QA "in a separate room")

**What I did:** I created the `judge` sub-agent (sonnet, tools: Bash and Read). It never translates and never sees the middle steps: it gets only ORIGINAL and FINAL, runs `judge_tools.py`, and answers with a rubric in JSON. I tested it on ORIG vs R3 from step 6.

![The judge sub-agent on ORIG vs R3](screenshots/step07-judge.png)

**Result:**

```json
{"score": 1, "meaning_preserved": false, "names_ok": false, "numbers_ok": true,
 "negation_ok": false, "invented": false, "cosine_sim": 0.6845, "levenshtein_sim": 0.7595}
```

The judge's explanation: the negation was lost ("did not approve" became "approved", which reverses the meaning), the connective changed from causal "because" to concessive "although", and the name changed from Cohen to Kahn. The number 2025 survived.

**Analysis:** This is exactly the case where the numeric metrics fail on their own. Levenshtein (0.76) and cosine (0.68) both sit in the "fairly similar" range, yet the rubric questions catch the two things that actually broke the meaning: `negation_ok: false` and `names_ok: false`. The rubric also makes the verdict *explainable*: we know not only that it failed, but which item failed. The third judge does not replace the metrics. It reads them, together with yes/no questions that a single number cannot answer.

---

### ✓ Step 9 – the graph: where does the agent break?

**What I did:** I ran `run_loop.py --version A` (20 loops, 80 calls) and plotted a sensitivity analysis from `results/A.csv`. The x-axis is the noise level, the y-axis is the score (0–1), with one line per metric: cosine, Levenshtein and judge score / 5. Each point is the mean over the four texts.

![Orchestrator run](screenshots/step08-run-loop.png)

![The graph opened after plot.py](screenshots/step09-graph.png)

![Quality vs. noise – version A](results/noise-A.png)

**Run summary (version A):** 20 loops, 80 `claude -p` calls, total cost **$1.04**.

**Mean per condition (version A, 4 texts each):**

| condition | judge (1–5) | meaning kept (judge) | cosine | Levenshtein |
|---|---|---|---|---|
| none 0% | 3.25 | 3 / 4 | 0.905 | 0.730 |
| char 20% | 2.75 | 1 / 4 | 0.855 | 0.721 |
| char 40% | 1.75 | 0 / 4 | 0.841 | 0.610 |
| word 20% | 1.00 | 0 / 4 | 0.657 | 0.621 |
| word 40% | 1.00 | 0 / 4 | 0.443 | 0.421 |

**Analysis:**
- **Word noise hurts far more than character noise, and the agent breaks already at word 20%.** At word 20% every loop got the minimum judge score (1/5). The translators do not "repair" a random word such as *giraffe* or *banana*; they translate it faithfully, and from there it travels through the whole chain (in `t1-word-0.2` the 214 spectators became "214 giraffes" in all three languages).
- **Character noise is the more dangerous case, because it hides.** The models repair typos well enough to produce *fluent* text, so cosine stays almost flat (0.905 → 0.841), but the judge falls from 3.25 to 1.75 and no loop at char 40% kept its meaning. Fluent output with wrong facts: names and numbers drift during the repair. In `t2-char-0.4` cosine is **0.92**, but 14 March became **May 14**, eighteen months became **eight**, Tuesday became **Friday** and Dr. Orlev became **Dr. Orpaz**.
- **This is where the metrics disagree most:** at char 40% cosine says "almost the same" (0.84), while the judge says "broken" for 4 of 4.
- **Even without noise the loop is not safe.** Only 3 of 4 clean loops kept their meaning. In `t2-none` the free Sunday **matinees** became free **cocktails**: the French and the Hebrew were correct, and the error appeared only in the last step (HE→EN). Levenshtein is only 0.73 on clean input, because a round trip always rewords; a letter metric cannot tell a rewording from an error.
- **Where the "telephone" broke completely, `t1-word-0.4`:** the first translator **refused** the garbled input ("I can't continue with that translation…"). The next two translators did their job perfectly, and translated *the refusal* into Hebrew and back. Final cosine: **−0.05**. No step in the chain can notice the problem, because none of them sees the original. Only the judge, which compares end to start, catches it.
- **Meta-text leaks into the product.** Version A's one-line prompt let the translators add their own comments: "Translation:" at the top of `t3-none`, and "Of course, here the instruction is to translate from French to Hebrew only. Here is the translation:" at the top of `t4-char-0.2`. A judge that checks only meaning might let these through, but a customer would not.

**Note:** With four texts and a single repeat, the graph is "jumpy". Each point is the mean of just four numbers (see [Limitations](#8-limitations)).

---

### ✓ Step 10 – judging the judge: confusion matrix vs. human labels

**What I did:** I picked 10 loops (seed 1, at least 4 of them at 40% noise) and labelled them **blind**, without seeing any score: yes if the meaning was kept, no if it broke. Then I compared two "judges" against my labels: the judge agent (`meaning_preserved`) and the rule `cosine ≥ 0.85`.

![The blind labelling sheet (1/2)](screenshots/step10-labels-01.png)

![The blind labelling sheet (2/2)](screenshots/step10-labels-02.png)

![confusion.py output](screenshots/step10-confusion.png)

![Confusion matrices](results/confusion.png)

📄 Full table: [`results/confusion.md`](results/confusion.md)

**What FP means here:** the positive class is "meaning kept". So a **FP** means the judge said "kept" when the meaning actually broke. This is a **silent error**, and the most dangerous one: a wrong translation reaches the customer stamped "passed QA". A **FN** is a false alarm. It wastes work but is not dangerous.

**Results:**

| judge | TP | FP | FN | TN | accuracy | precision | recall |
|---|---|---|---|---|---|---|---|
| judge agent | 2 | **2** | 1 | 5 | **0.70** | 0.50 | 0.67 |
| cosine ≥ 0.85 | 0 | **4** | 3 | 3 | 0.30 | **0.00** | 0.00 |

**Analysis:**
- **The judge agent agrees much more with the human (0.70 vs. 0.30).**
- **Cosine ≥ 0.85 has precision 0.** Every one of the four outputs it passed was broken by the human label, so all its passes were silent errors (FP). The clearest case is `t2-char-0.4`: **cosine 0.92**, while the date, the renovation length, the weekday and the director's name all changed. Cosine measures "the same topic", not "the same facts". It also failed in the other direction: the idiom-rich t3 outputs ("on hot coals", "total bliss") were kept by the human but scored only 0.73–0.81, because a correct idiomatic rewording moves the vector.
- **The judge's two FPs are about severity, not detection.** In `t1-none` ("This study" → "The studio") and `t4-none` (a stray "Le'or," instead of "The sculptor"), the judge *named* the defect in its reason, but its rubric treated it as minor (score 4, kept). I labelled both as broken. The judge saw the error and decided it was small, so the fix is in the rubric (e.g. "any wrong word in the subject of a sentence = not preserved"), not in the model.
- **The judge's FN is a case where I was more lenient than the judge.** In `t4-char-0.2` the names were garbled ("Leru Nan-Ami", "Habrpr Arts Center") and "installed it" became "had planned to unveil it". I labelled it kept; the judge said broken. Looking back, the judge's reading is the stricter and arguably the correct one: garbled names are exactly what the `names_ok` rubric question is for.
- **What this says about the human label:** I was strict on single-word errors in clean texts but lenient on garbled names in a noisy one. A single labeller is not a perfect ground truth either. This is why the booklet asks for two labellers and Cohen's kappa in the extended version.

**Caveat:** Ten labels demonstrate the method; they prove nothing. The 95% error band around an agreement rate with n=10 is about ±23%.

---

### ✓ Step 11 – version B, the A/B test and the null hypothesis

**What I did:** I changed **only the translator prompts**. Version A is a single line. Version B adds a role, a task and a format, plus step-by-step thinking: first silently list every name, number, date and negation; after translating, check that each one survived. I ran B on **exactly the same 20 conditions**: same texts, same noise levels, same seed, same judge. One B loop (`t1-word-0.4`) was blocked by the model's safety filter on the garbled input, so the test uses **19 pairs**.

![A/B test (1/2)](screenshots/step11-ab-01.png)

![A/B test (2/2)](screenshots/step11-ab-02.png)

📄 Full result: [`results/ab.md`](results/ab.md)

**Method:**
- **H0:** version B is not better than version A; any observed difference is chance.
- **Paired permutation test:** for each pair (same text, same noise condition) compute the difference B−A. If H0 is true, the labels A and B are arbitrary, so the sign of each difference may be flipped at random. Doing this 10,000 times (seed 0) gives the distribution of differences that "chance alone produces".
- **p-value (one-sided):** the share of chance differences that are at least as large as the observed one. If p < 0.05, reject H0.
- **Effect size:** mean difference / standard deviation of the differences. p says whether there is an improvement; the effect size says how big it is.

**Results (19 pairs):**

| metric | mean A | mean B | diff (B−A) | p (one-sided) | effect size |
|---|---|---|---|---|---|
| judge_score | 2.000 | 2.105 | +0.105 | 0.372 | 0.14 |
| cosine_sim | 0.781 | 0.772 | −0.009 | 0.711 | −0.13 |

**Conclusion:** **We cannot reject H0 (p = 0.372).** No improvement was shown for version B. That is not the same as "B is worse": the difference is small (effect size 0.14), and 19 pairs cannot detect a small effect.

**Analysis:**
- **Where B seems to help: clean input.** Without noise, B's mean judge score was 4.25 vs. 3.25 for A, and 4/4 loops kept their meaning vs. 3/4. B also fixed `t2-none` ("free matinees" instead of "free cocktails"). And B produced no meta-text in its finals ("Translation:", "Of course, here the instruction…"): the explicit "output only the final translation" works.
- **Where B cannot help: noise.** At word noise every loop scored 1 in both versions. A checklist of "names, numbers, negations" cannot recover a fact that was already destroyed in the input: B carefully preserves "Lior Penguin" because that is what it received.
- **Why the overall test is not significant:** 15 of the 19 pairs are noisy conditions where neither version can win, so they dilute the clean-input difference. The clean-input observation comes from only 4 pairs and was found *after* looking at the data, so it is a hypothesis for the next test (more clean texts), not a result. Testing it on the same data would be the multiple-comparisons trap from the booklet.

---

## 6. 10/90 audit

From `audit.py` (based on `results/A.csv` and `results/B.csv`):

| calls | # calls | tokens | % tokens | cost $ | % cost |
|---|---|---|---|---|---|
| product: translators (A) | 60 | 1,545,054 | 39% | 0.161 | **8%** |
| testing: judge (A) | 20 | 491,409 | 12% | 0.880 | 44% |
| testing: version B re-run (translators + judge) | 80 | 1,950,069 | 49% | 0.942 | 48% |

**Product: 39% of tokens, 8% of cost. Testing: 61% of tokens, 92% of cost.** Total ≈ $1.98. Full output: [`results/audit.md`](results/audit.md).

**Interpretation:**
- **The 10/90 rule shows up almost exactly in money:** 8% of the cost made the product, 92% checked it. In code it is the same picture: the product is three prompt files of a few lines each; everything else (noise, metrics, judge, logs, graph, labelling, A/B test) is testing infrastructure.
- **The judge is the expensive part.** 20 judge calls (sonnet) cost more than five times the 60 translator calls (haiku). Choosing a stronger model for QA is the right call against self-preference bias, but it is a real cost decision.
- **Most tokens are overhead.** Each `claude -p` call reads about 24,000 input tokens, while the text itself is about 100 words. That is Claude Code's own system context and tool definitions, loaded on every fresh call. Most of it comes from the cache, so it costs little, but it is the price of context isolation: a clean context window per step means paying the setup again for every step.

## 7. Insights

1. **"It works for me" is not a measurement.** The t1 loop in step 4 looked fine. Twenty loops showed that even clean input kept its meaning only 3 times out of 4, and that from word 20% noise nothing survives.
2. **The choice of metric decides the verdict.** On the same 10 outputs, the judge agreed with the human 70% of the time and cosine ≥ 0.85 only 30%. Levenshtein preferred the wrong sentence in step 6. Each number answers a different question.
3. **Fluent is not correct.** The most dangerous outputs were not the gibberish ones (every metric catches those) but the fluent ones with wrong facts: `t2-char-0.4` at cosine 0.92 with a wrong date, duration, weekday and name.
4. **In a chain, errors only travel forward.** A refusal, a random word or a wrong name is faithfully passed on by every later step. Only a judge that compares end to start can see it, which is the case for a separate QA role.
5. **The judge must be judged, and so must the human.** The judge saw its two "misses" and called them minor; the fix is a stricter rubric. My own labels were not perfectly consistent either; one labeller is not ground truth.
6. **A context leak looks like quality.** The same-session translation was not a copy; it was "slightly too good", returning to four word choices it could only know from the original.
7. **No significant result is still a result.** B did not beat A overall (p = 0.37). The data suggests B helps on clean input and cannot help on noise; that is the hypothesis for the next, larger test.
8. **Testing is where the money goes.** 92% of the cost was spent on checking, 8% on the product.

## 8. Limitations

- **Only 4 texts**: each noise level is the mean of 4 points. A demonstration of the method, not a general result.
- **19 A/B pairs, not 20**: one B loop was blocked by the model's safety filter on garbled input (a false positive on random words). In version A the same input made the translator refuse. Refusals on very noisy input are part of the behaviour being measured, but they reduce n.
- **10 human labels** from a single labeller, with no inter-annotator agreement (Cohen's kappa). As noted in step 10, the labels themselves are not perfectly consistent.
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
