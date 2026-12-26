"""Chapter coverage matrix for the four-level bank (OJAS ONE brief, section 9).

    python level_bank/coverage.py level_bank/chemistry/chemistry_11_structure_of_atom_map.json

Reads the chapter's key-point map and its four level files (same name with
_puc, _kcet, _neet, _jee instead of _map), then writes <name>_coverage.md next
to them and prints a summary. Exits with status 1 when a level file is
missing, when a question names an unknown key point, when a key point has no
PUC question, or when the same question appears in two levels.
"""
import json
import sys
from collections import Counter
from pathlib import Path

TRACKS = (("puc", "PU"), ("kcet", "K-CET"), ("neet", "NEET"), ("jee", "JEE Main"))


def norm(text):
    return " ".join(str(text).split()).casefold()


def main(map_path):
    map_path = Path(map_path)
    chapter = json.loads(map_path.read_text(encoding="utf-8"))
    points = chapter["key_points"]
    known = {p["id"] for p in points}
    stem = map_path.name[: -len("_map.json")]
    problems, by_point, summary, stems = [], {p["id"]: {} for p in points}, [], {}
    for track, label in TRACKS:
        path = map_path.with_name(f"{stem}_{track}.json")
        if not path.exists():
            problems.append(f"{label}: file {path.name} is missing")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data["questions"]
        for i, q in enumerate(rows, 1):
            qid = f"{track.upper()}-{i:03d}"
            for kp in q.get("kp", []):
                if kp not in known:
                    problems.append(f"{qid}: unknown key point {kp}")
                else:
                    by_point[kp].setdefault(track, []).append(qid)
            key = norm(q["stem"])
            if key in stems:
                problems.append(f"{qid}: same question as {stems[key]}")
            stems.setdefault(key, qid)
        summary.append((label, len(rows), Counter(q.get("difficulty", "?") for q in rows),
                        Counter(q["type"] for q in rows), Counter(q["answer"] for q in rows),
                        round(sum(q.get("seconds", 0) for q in rows) / max(1, len(rows)))))
    missing_pu = [p["id"] for p in points if "puc" not in by_point[p["id"]]]
    problems += [f"{kp}: no PU question" for kp in missing_pu]

    lines = [f"# Coverage matrix · {chapter['subject'].title()} · Class {chapter['class']} · {chapter['chapter']}", "",
             "All questions are original practice questions; no previous-year reference is claimed.", "",
             "| Level | Questions | Easy / Moderate / Hard | Avg time | Answer key (1/2/3/4) | Formats |",
             "|---|---|---|---|---|---|"]
    for label, n, diff, kinds, answers, avg in summary:
        lines.append(f"| {label} | {n} | {diff['easy']} / {diff['moderate']} / {diff['hard']} | {avg} s | "
                     + " / ".join(str(answers[k]) for k in range(1, 5)) + " | "
                     + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + " |")
    lines += ["", "| Key point | Topic › Subtopic | Learning point | PU | K-CET | NEET | JEE Main | More needed |",
              "|---|---|---|---|---|---|---|---|"]
    for p in points:
        cells = [", ".join(by_point[p["id"]].get(t, [])) or "—" for t, _ in TRACKS]
        more = "yes (no PU question)" if p["id"] in missing_pu else ""
        lines.append(f"| {p['id']} | {p['topic']} › {p['subtopic']} | {p['point']} | " + " | ".join(cells) + f" | {more} |")
    if problems:
        lines += ["", "## Problems", ""] + [f"- {x}" for x in problems]
    out = map_path.with_name(f"{stem}_coverage.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    covered = sum(1 for p in points if by_point[p["id"]])
    print(f"{chapter['chapter']}: {len(points)} key points, {covered} covered; matrix in {out.name}")
    for label, n, diff, kinds, answers, avg in summary:
        print(f"  {label:8} {n:3} questions  E/M/H {diff['easy']}/{diff['moderate']}/{diff['hard']}  avg {avg} s  "
              f"key {'/'.join(str(answers[k]) for k in range(1, 5))}")
    for x in problems[:30]:
        print("  PROBLEM:", x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1]))
