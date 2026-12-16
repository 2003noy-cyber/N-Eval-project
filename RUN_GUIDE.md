# מדריך הרצה – שיעור 9: לולאת התרגום (Windows / PowerShell 7)

כל הקבצים כבר מוכנים בתיקייה. בכל שלב יש פקודה להריץ, מה אמור לצאת, ומה לצלם.
שלבים שמסומנים ✓ הם נקודות הבקרה. **את הצילומים שלהם שומרים בתיקייה `screenshots\` בשמות שמופיעים כאן**, וה-README כבר מפנה אליהם.

> דרישות מוקדמות: Claude Code מחובר לחשבון (`claude` עובד בטרמינל), ‏`uv`, ‏`git`.
> אם `uv` לא מוכר: `winget install astral-sh.uv` ופתיחת טרמינל חדש.

---

## 0. הכנה – ה-Repository

```powershell
cd C:\biu09
git clone https://github.com/2003noy-cyber/Eval-poject.git Eval
# חלץ את תוכן ה-zip לתוך C:\biu09\Eval (כך ש-README.md נמצא ישירות בתיקייה, ליד התיקייה .git)
cd C:\biu09\Eval
```

> אם התיקייה `C:\biu09\Eval` כבר קיימת ולא מחוברת ל-repo: `cd C:\biu09\Eval`, ‏`git init`, ‏`git remote add origin https://github.com/2003noy-cyber/Eval-poject.git`, ‏`git branch -M main`.

## שלב 1 – הורדת מודל ההטמעה (ברקע)

טרמינל 2 (`Ctrl+Shift+T`), ומשאירים אותו לרוץ:

```powershell
cd C:\biu09\Eval
uv run --with sentence-transformers python -c "from sentence_transformers import SentenceTransformer as S; S('paraphrase-multilingual-MiniLM-L12-v2'); print('MODEL READY')"
```

צפוי: `MODEL READY` (הורדה של כ-470MB בפעם הראשונה).

## שלב 2 – סט הבדיקה (מוכן)

ארבעת הטקסטים בנושא **תיאטרון ואמנות** נמצאים ב-`texts\`:

| קובץ | סוג | מילים | מקרים קשים |
|---|---|---|---|
| t1 | תקציר אקדמי | 81 | 214 participants, p < .05, "did not predict" |
| t2 | ידיעה חדשותית | 70 | Dr. Maya Orlev, 14 March 2027, 420 / 310, 3,000 |
| t3 | פסקה עם ניבים | 78 | on pins and needles, knocked it out of the park, didn't bat an eyelid, break a leg |
| t4 | טקסט עובדתי | 79 | Lior Ben-Ami, Dana Shefer, 2019, 26, 1,850, 5 June 2020, "did not", "never" |

בדיקה עצמית: פותחים כל קובץ ובודקים שהמקרים הקשים באמת שם.

## שלב 3 – שלושת סוכני התרגום (מוכן)

```powershell
cd C:\biu09\Eval
claude
```

בתוך Claude Code מקלידים `/agents` ורואים `translator-fr`, ‏`translator-he`, ‏`translator-en`, ‏`judge`.
אם לא מופיעים: `/exit` ושוב `claude` מאותה תיקייה.
📸 (רשות) `screenshots\step03-agents.png`

## שלב 4 ✓ – לולאה ראשונה וניסוי דליפת הקשר

באותו session של Claude Code, מדביקים את **Prompt (a)**:

```text
Run the translation loop on texts\t1.txt with sub-agents:
1. give the text to translator-fr
2. give ONLY its French output to translator-he
3. give ONLY the Hebrew output to translator-en
Never show the original to translator-he or translator-en.
Use the Agent tool with subagent_type translator-fr (then -he, -en).
Save runs\t1-loop.md with 4 sections: original, French,
Hebrew, final English (blind).
```

ואחר כך את **Prompt (b)**:

```text
Now translate the Hebrew version back to English YOURSELF,
in this session. Append it to runs\t1-loop.md as
"final English (same session)". Then list every
difference between the two finals and the original.
```

📸 **`screenshots\step04-blind-loop.png`** – רואים שלוש קריאות נפרדות `Agent(translator-…)`.
📸 **`screenshots\step04-same-session.png`** – רשימת ההבדלים: הגרסה "באותה שיחה" קרובה יותר למקור. זו דליפת הקשר.

## שלב 5 – `noise.py`

```powershell
uv run noise.py texts\t4.txt --demo
uv run noise.py texts\t4.txt --type char --level 0.4 --seed 42
uv run noise.py texts\t4.txt --type char --level 0.4 --seed 42   # אותו פלט בדיוק
uv run noise.py texts\t4.txt --type char --level 0.4 --seed 7    # פלט אחר
```

📸 (רשות) `screenshots\step05-noise.png`

## שלב 6 ✓ – `judge_tools.py`

```powershell
uv run judge_tools.py --demo
```

צפוי (בערך): ‏Levenshtein נותן ל-R3 (השגוי) ציון **גבוה יותר** מ-R1, ו-cosine מדרג נכון (R1 גבוה בהרבה).
📸 **`screenshots\step06-judge-tools.png`**

## שלב 7 – סוכן השופט

ב-Claude Code:

```text
Use the judge sub-agent. ORIGINAL = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
FINAL = "Dr. Kahn approved the budget for 2025, although the report arrived late."
Write them to runs\orig.txt and runs\r3.txt first so the judge can run judge_tools.py on them.
```

צפוי: JSON עם `"meaning_preserved": false`, ובשדה reason יש אזכור של השלילה ו/או של Kahn.
📸 (רשות) `screenshots\step07-judge.png`

## שלב 8 – הרצת הסוכן המנהל (20 לולאות)

```powershell
uv run run_loop.py --version A
```

לוקח כמה דקות. בסוף: `results\A.csv` (20 שורות) ו-`runs\log-A.jsonl`, וגם שורת סיכום של קריאות, טוקנים, עלות וזמן.
אם מתקבלות שגיאות קצב (rate limit): `uv run run_loop.py --version A --workers 2 --resume`
📸 **`screenshots\step08-run-loop.png`** – סוף ההרצה עם שורת הסיכום.

## שלב 9 ✓ – הגרף

```powershell
uv run plot.py --version A
start results\noise-A.png
```

📸 **`screenshots\step09-graph.png`** – הגרף פתוח (הקובץ עצמו נשמר ב-`results\noise-A.png`).

## שלב 10 ✓ – שופטים את השופט

```powershell
uv run make_human_sheet.py
start results\human.csv
```

ב-Excel ממלאים בעמודה `human_kept` את הערך **yes** (המשמעות נשמרה) או **no** (המשמעות נשברה) לכל שורה. **לא מסתכלים על ציונים.** שומרים כ-CSV.

```powershell
uv run confusion.py
```

📸 **`screenshots\step10-labels.png`** – הגיליון המתויג.
📸 **`screenshots\step10-confusion.png`** – הפלט של confusion.py (או `results\confusion.png`).

## שלב 11 ✓ – גרסה B ומבחן A/B

```powershell
uv run run_loop.py --version B
uv run ab_test.py
```

📸 **`screenshots\step11-ab.png`** – הטבלה וה-Conclusion.

## שלב 12 – ביקורת 10/90 ושליחה אליי

```powershell
uv run audit.py
```

**שלח לי:** את התיקיות `results\` ו-`runs\` (כולל `t1-loop.md`), את פלט `audit.py`, ואת צילומי המסך.
אני אכתוב את `evals.md`, ואמלא ב-README את הניתוחים והתובנות לפי המספרים האמיתיים שלך.

## העלאה ל-GitHub

```powershell
git add .
git commit -m "L09 - Evals: translation loop, noise, judges, confusion matrix, A/B test"
git push -u origin main
```

בודקים שה-repo **ציבורי** (Settings → General → Danger Zone → Change visibility), או מוסיפים את `rmisegal@gmail.com` כ-Collaborator. אחרי זה פותחים את הקישור בחלון גלישה בסתר ומוודאים שהוא נפתח.
