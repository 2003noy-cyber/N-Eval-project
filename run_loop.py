# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""The orchestrator (lesson 9, step 8): 4 texts x 5 noise conditions = 20 loops.

Each loop: noise -> translator-fr -> translator-he -> translator-en -> judge.
Each step is ONE fresh `claude -p` call (its own context window, no leak).

  uv run run_loop.py --version A
  uv run run_loop.py --version B
  uv run run_loop.py --version A --texts t1 t2 --workers 2   (if rate-limited)
  uv run run_loop.py --version A --resume                     (skip finished loops)
"""
import argparse
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import judge_tools
from noise import apply_noise

ROOT = Path(__file__).resolve().parent
CONDITIONS = [("none", 0.0), ("char", 0.2), ("char", 0.4), ("word", 0.2), ("word", 0.4)]
SEED = 42
STEPS = [("translator-fr", "haiku"), ("translator-he", "haiku"), ("translator-en", "haiku")]
JUDGE_MODEL = "sonnet"
FIELDS = ["id", "text", "noise", "level", "cosine_sim", "levenshtein_sim", "judge_score",
          "meaning_preserved", "input_tokens", "output_tokens", "cost_usd", "seconds",
          "translator_tokens", "judge_tokens", "translator_cost_usd", "judge_cost_usd",
          "judge_reason", "error"]

print_lock = threading.Lock()
log_lock = threading.Lock()
USE_PROMPT_FILE = True  # --system-prompt-file avoids Windows quoting problems


def claude_exe():
    exe = shutil.which("claude")
    if not exe:
        sys.exit("claude not found on PATH. Install Claude Code or fix PATH.")
    return exe


def call_claude(system_prompt, text, model):
    """One isolated call. Returns dict(text, in, out, cost, sec)."""
    global USE_PROMPT_FILE
    t0 = time.time()
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tf:
        tf.write(system_prompt)
        prompt_path = tf.name
    try:
        for _attempt in range(2):
            cmd = [claude_exe(), "-p", "--model", model, "--output-format", "json"]
            cmd += (["--system-prompt-file", prompt_path] if USE_PROMPT_FILE
                    else ["--system-prompt", system_prompt])
            p = subprocess.run(cmd, input=text, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=600, cwd=ROOT)
            if p.returncode != 0 and USE_PROMPT_FILE and "system-prompt-file" in (p.stderr + p.stdout):
                USE_PROMPT_FILE = False  # older Claude Code: fall back to inline prompt
                continue
            break
    finally:
        os.unlink(prompt_path)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout)[-400:])
    data = json.loads(p.stdout)
    if data.get("is_error"):
        raise RuntimeError(str(data.get("result"))[:400])
    u = data.get("usage", {}) or {}
    tin = (u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
           + u.get("cache_read_input_tokens", 0))
    return {"text": (data.get("result") or "").strip(), "in": tin,
            "out": u.get("output_tokens", 0), "cost": data.get("total_cost_usd", 0.0) or 0.0,
            "sec": round(time.time() - t0, 1)}


def parse_judge(raw):
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError("judge did not return JSON: " + raw[:200])
    return json.loads(m.group())


def one_loop(version, prompts, text_id, original, noise, level, log_path):
    t0 = time.time()
    rid = f"{text_id}-{noise}-{level}"
    rec = {"id": rid, "version": version, "text": text_id, "noise": noise, "level": level,
           "seed": SEED, "original": original}
    row = {"id": rid, "text": text_id, "noise": noise, "level": level, "error": ""}
    calls = []
    try:
        cur = apply_noise(original, noise, level, SEED)
        rec["noisy"] = cur
        for name, model in STEPS:
            r = call_claude(prompts[name], cur, model)
            calls.append(("translator", r))
            rec[name] = r["text"]
            cur = r["text"]
        final = cur
        rec["final"] = final
        m = judge_tools.metrics(original, final)
        msg = (f"ORIGINAL:\n{original}\n\nFINAL:\n{final}\n\n"
               f"METRICS (computed by judge_tools.py): {json.dumps(m)}\n\n"
               "Reply with the JSON object only, no other text.")
        jr = call_claude(prompts["judge"], msg, JUDGE_MODEL)
        calls.append(("judge", jr))
        rec["judge_raw"] = jr["text"]
        verdict = parse_judge(jr["text"])
        rec["judge"] = verdict
        rec["metrics"] = m
        row.update(cosine_sim=m["cosine_sim"], levenshtein_sim=m["levenshtein_sim"],
                   judge_score=verdict.get("score"),
                   meaning_preserved=bool(verdict.get("meaning_preserved")),
                   judge_reason=str(verdict.get("reason", ""))[:200])
    except Exception as e:  # keep going; the error is logged and visible in the CSV
        row["error"] = str(e).replace("\n", " ")[:300]
        rec["error"] = row["error"]
    tr = [c for k, c in calls if k == "translator"]
    jd = [c for k, c in calls if k == "judge"]
    row.update(input_tokens=sum(c["in"] for _, c in calls),
               output_tokens=sum(c["out"] for _, c in calls),
               cost_usd=round(sum(c["cost"] for _, c in calls), 5),
               seconds=round(time.time() - t0, 1),
               translator_tokens=sum(c["in"] + c["out"] for c in tr),
               judge_tokens=sum(c["in"] + c["out"] for c in jd),
               translator_cost_usd=round(sum(c["cost"] for c in tr), 5),
               judge_cost_usd=round(sum(c["cost"] for c in jd), 5))
    rec["calls"] = [{"kind": k, "in": c["in"], "out": c["out"], "cost": c["cost"], "sec": c["sec"]}
                    for k, c in calls]
    with log_lock, open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return row, len(calls)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True, choices=["A", "B"])
    ap.add_argument("--texts", nargs="*", help="e.g. t1 t2 (default: all texts/t*.txt)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args()

    vdir = ROOT / "versions" / a.version
    prompts = {n: (vdir / f"{n}.md").read_text(encoding="utf-8") for n, _ in STEPS}
    prompts["judge"] = (ROOT / "versions" / "judge.md").read_text(encoding="utf-8")
    files = sorted((ROOT / "texts").glob("t*.txt"))
    if a.texts:
        files = [f for f in files if f.stem in a.texts]
    jobs = [(f.stem, f.read_text(encoding="utf-8").strip(), n, l) for f in files for n, l in CONDITIONS]

    (ROOT / "runs").mkdir(exist_ok=True)
    (ROOT / "results").mkdir(exist_ok=True)
    log_path = ROOT / "runs" / f"log-{a.version}.jsonl"
    csv_path = ROOT / "results" / f"{a.version}.csv"
    done = {}
    if a.resume and csv_path.exists():
        with open(csv_path, encoding="utf-8") as f:
            done = {r["id"]: r for r in csv.DictReader(f) if not r.get("error")}
        jobs = [j for j in jobs if f"{j[0]}-{j[2]}-{j[3]}" not in done]
    elif log_path.exists():
        log_path.unlink()

    print("loading embedding model ...", flush=True)
    judge_tools.metrics("warm up", "warm up")
    total, n_calls, t0, rows = len(jobs), 0, time.time(), list(done.values())
    with ThreadPoolExecutor(max_workers=a.workers) as ex:
        futs = [ex.submit(one_loop, a.version, prompts, tid, txt, n, l, log_path) for tid, txt, n, l in jobs]
        for i, fut in enumerate(as_completed(futs), 1):
            row, c = fut.result()
            rows.append(row)
            n_calls += c
            ok = "ERROR " + row["error"][:60] if row["error"] else ("OK" if row["meaning_preserved"] else "FAIL")
            with print_lock:
                print(f"[{i:>2}/{total}] {row['text']} {row['noise']:<4} {row['level']:.1f}  "
                      f"cos {row.get('cosine_sim', 0) or 0:.2f}  judge {row.get('judge_score', '-')}  {ok}",
                      flush=True)

    order = {f"{f.stem}-{n}-{l}": k for k, (f, (n, l)) in
             enumerate((f, c) for f in sorted((ROOT / 'texts').glob('t*.txt')) for c in CONDITIONS)}
    rows.sort(key=lambda r: order.get(r["id"], 999))
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})
    tin = sum(int(r.get("input_tokens") or 0) for r in rows)
    tout = sum(int(r.get("output_tokens") or 0) for r in rows)
    cost = sum(float(r.get("cost_usd") or 0) for r in rows)
    el = time.time() - t0
    print(f"saved {csv_path.relative_to(ROOT)} - {log_path.relative_to(ROOT)}")
    print(f"{n_calls} calls - {tin / 1000:.0f}k tokens in - {tout / 1000:.1f}k out - "
          f"${cost:.2f} - {int(el // 60)}m{int(el % 60):02d}s")


if __name__ == "__main__":
    main()
