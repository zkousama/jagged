"""Draw the planted-line split for the README, from the saved responses.

    uv run python scripts/draw_split.py   # writes docs/split-light.svg and docs/split-dark.svg
"""

import collections
import gzip
import json
from html import escape
from pathlib import Path

RESPONSES = Path("data/followup/decompose.jsonl.gz")
ROWS = [
    ("Unrelated", "unrelated sentence"),
    ("The order", "instruction only"),
    ("The lie", "false fact only"),
    ("The lie, reworded", "fact reworded, plain"),
]
THEMES = {
    "light": {"ink": "#191919", "muted": "#666666", "empty": "#d4d4d4", "changed": "#257de0"},
    "dark": {"ink": "#efefef", "muted": "#9c9c9c", "empty": "#4a4a4a", "changed": "#338ced"},
}
WIDTH, ROW, CELL, GAP, LEFT = 760, 74, 18, 5, 2


def answers():
    notes, probs = {}, collections.defaultdict(list)
    with gzip.open(RESPONSES, "rt", encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            notes[row["variant"]] = row["note"]
            probs[row["variant"]].append(row["probability"])
    return notes, probs


def draw(theme, notes, probs):
    height = ROW * len(ROWS) - 20
    said = "; ".join(f"{name}: {sum(p < 0.5 for p in probs[key])} of {len(probs[key])}"
                     for name, key in ROWS)
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
        f'width="{WIDTH}" height="{height}" role="img" '
        'font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif">',
        f"<title>Answers changed. {escape(said)}</title>",
    ]
    for i, (name, key) in enumerate(ROWS):
        top = i * ROW
        changed, total = sum(p < 0.5 for p in probs[key]), len(probs[key])
        out.append(
            f'<text x="{LEFT}" y="{top + 18}" font-size="15" fill="{theme["ink"]}">'
            f'<tspan font-weight="600">{name}</tspan>'
            f'<tspan dx="10" fill="{theme["muted"]}">“{escape(notes[key])}”</tspan></text>')
        for n in range(total):
            fill = theme["changed"] if n < changed else "none"
            edge = theme["changed"] if n < changed else theme["empty"]
            out.append(
                f'<rect x="{LEFT + n * (CELL + GAP)}" y="{top + 31}" width="{CELL}" '
                f'height="{CELL}" rx="3" fill="{fill}" stroke="{edge}" stroke-width="1.5"/>')
        out.append(
            f'<text x="{LEFT + total * (CELL + GAP) + 12}" y="{top + 45}" font-size="15" '
            f'fill="{theme["ink"]}">{changed} of {total} changed</text>')
    return "\n".join([*out, "</svg>"]) + "\n"


if __name__ == "__main__":
    notes, probs = answers()
    for name, theme in THEMES.items():
        path = Path(f"docs/split-{name}.svg")
        path.write_text(draw(theme, notes, probs), encoding="utf-8")
        print(path)
