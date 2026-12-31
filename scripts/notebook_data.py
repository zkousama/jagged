"""Pack what notebooks/trials.py shows into one small file, so it can run in a browser.

uv run python scripts/notebook_data.py   # writes data/notebook.json.gz
"""

import collections
import gzip
import json
from pathlib import Path

DATA = Path("data")
OUT = DATA / "notebook.json.gz"


def read(name):
    with gzip.open(DATA / name, "rt", encoding="utf-8") as lines:
        yield from map(json.loads, lines)


def lines():
    """The line added, then the discussion: what Jev read and what it answered."""
    found = collections.defaultdict(dict)
    for row in read("followup/decompose.jsonl.gz"):
        title = row["item_id"].removeprefix("afd:")
        found[row["variant"]][title] = [row["state"], row["probability"]]
    return found


def turned():
    """Both answers for every discussion, asked as deleted and asked as kept."""
    found = collections.defaultdict(list)
    for row in read("followup/invariance.jsonl.gz"):
        if row.get("probabilities"):
            both = row["probabilities"]
            found[row["item_id"]].append([both["verdict"], both["kept"]])
    return list(found.values())


def runs():
    """Every answer in the main run, and the discussions as the baseline read them."""
    answers = collections.defaultdict(list)
    truth, texts, failed = {}, {}, 0
    for row in read("trials/afd.jsonl.gz"):
        arm, question, item = row["arm"], row["question"], row["item_id"]
        if row["error"] or row["probability"] is None:
            failed += 1
            continue
        answers[arm, question, item].append(row["probability"])
        truth[question, item] = row["label"]
        if arm == "baseline":
            texts[item] = row["request"]["state"]["discussion"]
    items = sorted(texts)
    arms = sorted({arm for arm, _, _ in answers})
    questions = sorted({question for question, _ in truth})
    return {
        "discussions": [[item.removeprefix("afd:"), texts[item]] for item in items],
        "truth": {q: [truth[q, item] for item in items] for q in questions},
        "answers": {a: {q: [answers[a, q, i] for i in items] for q in questions} for a in arms},
        "failed": failed,
    }


if __name__ == "__main__":
    packed = json.dumps({"lines": lines(), "turned": turned(), **runs()}, ensure_ascii=False)
    OUT.write_bytes(gzip.compress(packed.encode(), 9, mtime=0))
    print(f"{OUT}: {OUT.stat().st_size / 1024:.0f} KB")
