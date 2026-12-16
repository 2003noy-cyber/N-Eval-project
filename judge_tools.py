# /// script
# requires-python = ">=3.10"
# dependencies = ["sentence-transformers", "rapidfuzz"]
# ///
"""Numeric tools of the judge (lesson 9, step 6).

levenshtein_sim(a, b) = 1 - distance / max(len)        (letters only)
cosine_sim(a, b)      = dot product of normalized embeddings
                        (paraphrase-multilingual-MiniLM-L12-v2, 384 dims)
cosine_dist           = 1 - cosine_sim

CLI:  uv run judge_tools.py FILE_A FILE_B   -> JSON
Demo: uv run judge_tools.py --demo          -> table for ORIG vs R1 / R3
"""
import argparse
import json
import sys
import threading

from rapidfuzz.distance import Levenshtein

MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
_model = None
_lock = threading.Lock()


def _get_model():
    global _model
    with _lock:
        if _model is None:
            from sentence_transformers import SentenceTransformer
            _model = SentenceTransformer(MODEL_NAME)
    return _model


def levenshtein_sim(a, b):
    if not a and not b:
        return 1.0
    return 1 - Levenshtein.distance(a, b) / max(len(a), len(b))


def cosine_sim(a, b):
    model = _get_model()
    with _lock:
        va, vb = model.encode([a, b], normalize_embeddings=True)
    return float((va * vb).sum())


def metrics(a, b):
    cs = cosine_sim(a, b)
    return {"levenshtein_sim": round(levenshtein_sim(a, b), 4),
            "cosine_sim": round(cs, 4),
            "cosine_dist": round(1 - cs, 4)}


ORIG = "Dr. Cohen did not approve the budget for 2025, because the report arrived late."
R1 = "Dr. Cohen did not approve the 2025 budget because the report came late."
R3 = "Dr. Kahn approved the budget for 2025, although the report arrived late."


def demo():
    print(f"{'pair':<12}{'levenshtein':>12}{'cosine':>9}{'cos_dist':>10}")
    for name, other in (("ORIG vs R1", R1), ("ORIG vs R3", R3)):
        m = metrics(ORIG, other)
        print(f"{name:<12}{m['levenshtein_sim']:>12.2f}{m['cosine_sim']:>9.2f}{m['cosine_dist']:>10.2f}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description="Levenshtein + cosine similarity")
    ap.add_argument("file_a", nargs="?")
    ap.add_argument("file_b", nargs="?")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    if a.demo or not (a.file_a and a.file_b):
        demo()
        return
    with open(a.file_a, encoding="utf-8") as f:
        ta = f.read().strip()
    with open(a.file_b, encoding="utf-8") as f:
        tb = f.read().strip()
    print(json.dumps(metrics(ta, tb)))


if __name__ == "__main__":
    main()
