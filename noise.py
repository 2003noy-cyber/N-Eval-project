# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Controlled noise for the translation loop (lesson 9, step 5).

char_noise: a fraction `level` of the letters is replaced by a keyboard
neighbour, deleted, or swapped with the next letter.
word_noise: a fraction `level` of the words is replaced by random unrelated
English words. Same seed -> same output. Punctuation is kept.

CLI:  uv run noise.py FILE --type char|word --level 0.2 --seed 42
Demo: uv run noise.py texts/t4.txt --demo
"""
import argparse
import random
import re
import sys

ROWS = ["qwertyuiop", "asdfghjkl", "zxcvbnm"]
NEIGHBOURS = {}
for r, row in enumerate(ROWS):
    for c, ch in enumerate(row):
        near = []
        for dr in (-1, 0, 1):
            rr = r + dr
            if 0 <= rr < len(ROWS):
                for dc in (-1, 0, 1):
                    cc = c + dc
                    if (dr or dc) and 0 <= cc < len(ROWS[rr]):
                        near.append(ROWS[rr][cc])
        NEIGHBOURS[ch] = near

RANDOM_WORDS = ["banana", "spaceship", "violin", "pillow", "volcano", "bicycle",
                "penguin", "umbrella", "carpet", "rocket", "giraffe", "teapot",
                "lantern", "cactus", "harbor", "pencil", "dolphin", "marble"]


def _neighbour(ch, rng):
    low = ch.lower()
    if low not in NEIGHBOURS:
        return ch
    new = rng.choice(NEIGHBOURS[low])
    return new.upper() if ch.isupper() else new


def char_noise(text, level, seed=42):
    """Corrupt a fraction `level` of the letters (replace / delete / swap)."""
    rng = random.Random(seed)
    chars = list(text)
    letters = [i for i, ch in enumerate(chars) if ch.isalpha()]
    k = round(level * len(letters))
    targets = sorted(rng.sample(letters, k), reverse=True)  # right to left keeps indices valid
    for i in targets:
        op = rng.choice(["replace", "delete", "swap"])
        if op == "replace":
            chars[i] = _neighbour(chars[i], rng)
        elif op == "delete":
            del chars[i]
        elif i + 1 < len(chars) and chars[i + 1].isalpha():
            chars[i], chars[i + 1] = chars[i + 1], chars[i]
        else:
            chars[i] = _neighbour(chars[i], rng)
    return "".join(chars)


WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")


def word_noise(text, level, seed=42):
    """Replace a fraction `level` of the words with unrelated English words."""
    rng = random.Random(seed)
    matches = list(WORD_RE.finditer(text))
    k = round(level * len(matches))
    chosen = sorted(rng.sample(range(len(matches)), k), reverse=True)
    out = text
    for idx in chosen:
        m = matches[idx]
        new = rng.choice(RANDOM_WORDS)
        if m.group()[0].isupper():
            new = new.capitalize()
        out = out[:m.start()] + new + out[m.end():]
    return out


def apply_noise(text, kind, level, seed=42):
    if kind == "none" or level == 0:
        return text
    if kind == "char":
        return char_noise(text, level, seed)
    if kind == "word":
        return word_noise(text, level, seed)
    raise ValueError(f"unknown noise type: {kind}")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--type", choices=["char", "word"], default="char")
    ap.add_argument("--level", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--demo", action="store_true", help="print char/word at 20%% and 40%%")
    a = ap.parse_args()
    with open(a.file, encoding="utf-8") as f:
        text = f.read().strip()
    if a.demo:
        print(f"original : {text}\n")
        for kind in ("char", "word"):
            for lvl in (0.2, 0.4):
                print(f"{kind} {int(lvl * 100)}%: {apply_noise(text, kind, lvl, a.seed)}\n")
    else:
        print(apply_noise(text, a.type, a.level, a.seed))


if __name__ == "__main__":
    main()
