"""Spread the answer key of a level file evenly over options 1–4.

    python level_bank/balance.py level_bank/chemistry/<file>.json

Moves the options of MCQ, numerical and matching questions so that each
position is the correct answer about equally often (a skewed key lets
students guess). Assertion–reason and two-statement questions keep their
conventional option order. Hints never refer to option numbers, so they stay
valid; the importer adds "(n) answer." in front of each hint itself.
Deterministic: running it again gives the same file.
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

FIXED = ("assertion-reason", "statement")


def fixed_order(q):
    if q["options"][0] in ("One", "Only one", "1", "Zero"):
        return True  # counted answers stay in counting order
    return q["type"] in FIXED and q["options"][0].startswith(("Both", "Statement", "A is"))


def write(path, data):
    """One question per line, so files stay readable and diffs stay small."""
    head = {k: v for k, v in data.items() if k != "questions"}
    lines = [json.dumps(q, ensure_ascii=False) for q in data["questions"]]
    text = json.dumps(head, ensure_ascii=False)[:-1] + ',\n"questions": [\n' + ",\n".join(lines) + "\n]}\n"
    json.loads(text)
    path.write_text(text, encoding="utf-8", newline="\n")


def main(path):
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    rows = data["questions"]
    rng = random.Random(path.name)
    counts = Counter(q["answer"] for q in rows if fixed_order(q))
    movable = [q for q in rows if not fixed_order(q)]
    target = len(rows) / 4
    for q in movable:
        need = sorted(range(1, 5), key=lambda k: (counts[k] - target, rng.random()))
        new = need[0]
        correct = q["options"][q["answer"] - 1]
        others = [o for i, o in enumerate(q["options"], 1) if i != q["answer"]]
        rng.shuffle(others)
        others.insert(new - 1, correct)
        q["options"], q["answer"] = others, new
        counts[new] += 1
    write(path, data)
    print(path.name, "answer key:", dict(sorted(Counter(q["answer"] for q in rows).items())))


if __name__ == "__main__":
    for name in sys.argv[1:]:
        main(name)
