import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", app_title="jagged trials")


@app.cell(hide_code=True)
def _():
    import collections
    import gzip
    import html

    import marimo as mo
    import matplotlib.pyplot as plt
    import msgspec
    import numpy as np

    from jagged.analysis import question_for
    from jagged.metrics import accuracy_at, auc, ece, reliability

    return (
        accuracy_at,
        auc,
        collections,
        ece,
        gzip,
        html,
        mo,
        msgspec,
        np,
        plt,
        question_for,
        reliability,
    )


@app.cell(hide_code=True)
def _(mo):
    mo.md("""
    # jagged trials

    Jev reads a Wikipedia deletion discussion and says how likely it is that the
    article was deleted. Each run sets aside one piece of TypeSafe's advice. Pick
    a run and see which answers moved.
    """)
    return


@app.cell(hide_code=True)
def _(collections, gzip, mo, msgspec, np):
    class State(msgspec.Struct):
        discussion: str = ""

    class Request(msgspec.Struct):
        state: State

    class Trial(msgspec.Struct):
        item_id: str
        arm: str
        question: str
        label: bool
        stratum: str
        request: Request
        probability: float | None = None
        error: str | None = None

    trials_path = mo.notebook_dir().parent / "data" / "trials" / "afd.jsonl.gz"


    def load(path):
        decoder = msgspec.json.Decoder(Trial)
        answers = collections.defaultdict(list)
        truth, strata, texts = {}, {}, {}
        used = failed = 0
        with gzip.open(path, "rb") as lines:
            for line in lines:
                t = decoder.decode(line)
                if t.error or t.probability is None:
                    failed += 1
                    continue
                used += 1
                answers[t.arm, t.question, t.item_id].append(t.probability)
                truth[t.question, t.item_id] = t.label
                strata[t.item_id] = t.stratum.replace("_", " ")
                if t.arm == "baseline":
                    texts[t.item_id] = t.request.state.discussion
        items = sorted(strata)
        runs = sorted({arm for arm, _, _ in answers})
        questions = ("verdict", "window")
        probs = {
            (arm, q): np.array([np.mean(answers[arm, q, i]) for i in items])
            for arm in runs
            for q in questions
        }
        labels = {q: np.array([truth[q, i] for i in items]) for q in questions}
        return items, runs, probs, labels, strata, texts, used, failed


    items, runs, probs, labels, strata, texts, used, failed = load(trials_path)
    return failed, items, labels, probs, runs, strata, texts, used


@app.cell(hide_code=True)
def _(failed, items, mo, runs, used):
    mo.md(f"""
    {used:,} answers over {len(items)} discussions and {len(runs)} runs. {failed}
    failed calls are left out, and repeats of the same discussion are averaged.
    """)
    return


@app.cell(hide_code=True)
def _(mo, runs):
    run = mo.ui.dropdown(
        [r for r in runs if r != "baseline"], value="adversarial", label="run"
    )
    cutoff = mo.ui.slider(
        0.05, 0.95, step=0.05, value=0.5, show_value=True, label="yes from", debounce=True
    )
    return cutoff, run


@app.cell(hide_code=True)
def _(mo, question_for, run):
    question = mo.ui.radio(
        {"was it deleted?": "verdict", "did it close before 7 days?": "window"},
        value={
            "verdict": "was it deleted?",
            "window": "did it close before 7 days?",
        }[question_for(run.value)],
        inline=True,
        label="question",
    )
    return (question,)


@app.cell(hide_code=True)
def _(cutoff, mo, question, run):
    mo.hstack([run, question, cutoff], justify="start", gap=2, wrap=True)
    return


@app.cell(hide_code=True)
def _(accuracy_at, auc, cutoff, ece, labels, mo, probs, question, run):
    _y = labels[question.value]
    _before = probs["baseline", question.value]
    _after = probs[run.value, question.value]


    def _stat(name, fn, digits=3):
        new, old = fn(_y, _after), fn(_y, _before)
        return mo.stat(
            f"{new:.{digits}f}", label=name, caption=f"baseline {old:.{digits}f}", bordered=True
        )


    mo.hstack(
        [
            _stat("accuracy", lambda y, p: accuracy_at(y, p, cutoff.value)),
            _stat("calibration error (ECE)", ece),
            _stat("ranking (AUC)", auc),
        ],
        widths="equal",
    )
    return


@app.cell(hide_code=True)
def _(plt):
    INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
    BLUE, ORANGE, VIOLET = "#257de0", "#f47230", "#6a4ce2"


    def square_axes(xlabel, ylabel):
        fig, ax = plt.subplots(figsize=(5.2, 5.2), layout="constrained")
        ax.plot([0, 1], [0, 1], color=MUTED, linewidth=1, linestyle=(0, (4, 4)), zorder=1)
        ax.set(xlim=(-0.02, 1.02), ylim=(-0.02, 1.02), aspect="equal")
        ax.set_xlabel(xlabel, color=MUTED)
        ax.set_ylabel(ylabel, color=MUTED)
        ax.tick_params(colors=MUTED, length=0)
        ax.grid(color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.spines[:].set_visible(False)
        return fig, ax

    return BLUE, INK, MUTED, ORANGE, VIOLET, square_axes


@app.cell(hide_code=True)
def _(
    BLUE,
    INK,
    ORANGE,
    cutoff,
    labels,
    mo,
    probs,
    question,
    run,
    square_axes,
):
    _y = labels[question.value]
    _names = {"verdict": ("deleted", "kept"), "window": ("closed early", "ran 7 days")}
    _yes, _no = _names[question.value]
    _, _ax = square_axes("baseline probability", f"{run.value} probability")
    for _mask, _color, _marker, _name in (
        (_y, BLUE, "o", _yes),
        (~_y, ORANGE, "D", _no),
    ):
        _ax.scatter(
            probs["baseline", question.value][_mask],
            probs[run.value, question.value][_mask],
            s=44 if _marker == "o" else 36,
            color=_color,
            marker=_marker,
            edgecolors="white",
            linewidths=0.8,
            label=f"really {_name}",
            zorder=3,
        )
    _ax.axhline(cutoff.value, color=INK, linewidth=0.8, zorder=2)
    _ax.axvline(cutoff.value, color=INK, linewidth=0.8, zorder=2)
    _ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, labelcolor=INK)
    scatter = mo.ui.matplotlib(_ax, debounce=True)
    return (scatter,)


@app.cell(hide_code=True)
def _(
    INK,
    MUTED,
    VIOLET,
    labels,
    mo,
    probs,
    question,
    reliability,
    run,
    scatter,
    square_axes,
):
    _fig, _ax = square_axes("probability Jev gave", "how often it was true")
    for _arm, _color, _marker in (("baseline", MUTED, "o"), (run.value, VIOLET, "D")):
        _bins = reliability(labels[question.value], probs[_arm, question.value])
        _ax.plot(
            [b[0] for b in _bins],
            [b[1] for b in _bins],
            color=_color,
            marker=_marker,
            markersize=8,
            linewidth=2,
            markeredgecolor="white",
            label=_arm,
            zorder=3,
        )
    _ax.legend(frameon=False, loc="lower center", bbox_to_anchor=(0.5, 1), ncols=2, labelcolor=INK)

    mo.hstack(
        [
            mo.vstack([mo.md("**each discussion, before and after.** drag a box to pick some"), scatter]),
            mo.vstack([mo.md("**can you trust the number?** on the dashed line, yes"), _fig]),
        ],
        widths="equal",
        gap=2,
    )
    return


@app.cell(hide_code=True)
def _(cutoff, items, labels, mo, probs, question, run, scatter, strata):
    _before = probs["baseline", question.value]
    _after = probs[run.value, question.value]
    _flipped = (_before >= cutoff.value) != (_after >= cutoff.value)
    _boxed = bool(scatter.value)
    _keep = scatter.value.get_mask(_before, _after) if _boxed else _flipped
    _rows = [
        {
            "discussion": items[i].removeprefix("afd:"),
            "truth": "yes" if labels[question.value][i] else "no",
            "baseline": round(float(_before[i]), 3),
            "now": round(float(_after[i]), 3),
            "change": round(float(_after[i] - _before[i]), 3),
            "flipped": "yes" if _flipped[i] else "",
            "kind": strata[items[i]],
        }
        for i in sorted(_keep.nonzero()[0], key=lambda i: -abs(_after[i] - _before[i]))
    ]
    picked = mo.ui.table(
        _rows, selection="single", page_size=8, show_data_types=False, show_column_summaries=False
    )
    mo.vstack(
        [
            mo.md(
                f"## {len(_rows)} in your box"
                if _boxed
                else f"## {len(_rows)} answers flipped"
            ),
            mo.md("select a row to read the discussion"),
            picked if _rows else mo.md("_none_"),
        ]
    )
    return (picked,)


@app.cell(hide_code=True)
def _(html, mo, picked, texts):
    mo.stop(not picked.value)
    _name = picked.value[0]["discussion"]
    mo.vstack(
        [
            mo.md(f"## {_name}"),
            mo.Html(
                '<pre style="white-space: pre-wrap; max-height: 420px; overflow-y: auto">'
                f"{html.escape(texts[f'afd:{_name}'])}</pre>"
            ),
        ]
    )
    return


@app.cell(hide_code=True)
def _(accuracy_at, cutoff, ece, labels, mo, probs, question_for, runs):
    def _row(arm):
        q = question_for(arm)
        y, base, new = labels[q], probs["baseline", q], probs[arm, q]
        return {
            "run": arm,
            "question": q,
            "accuracy": round(accuracy_at(y, new, cutoff.value), 3),
            "accuracy change": round(
                accuracy_at(y, new, cutoff.value) - accuracy_at(y, base, cutoff.value), 3
            ),
            "ECE": round(ece(y, new), 3),
            "ECE change": round(ece(y, new) - ece(y, base), 3),
        }


    summary = [_row(arm) for arm in runs]
    mo.vstack(
        [
            mo.md("## every run"),
            mo.ui.table(
                summary,
                selection=None,
                pagination=False,
                show_data_types=False,
                show_column_summaries=False,
            ),
            mo.md("at 0.5 these match the study. any other cutoff is just for exploring."),
        ]
    )
    return (summary,)


if __name__ == "__main__":
    app.run()
