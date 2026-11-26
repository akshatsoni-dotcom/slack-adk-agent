"""Custom Python tool: a deterministic weighted scoring matrix.

Why a tool and not just "ask the model"? LLMs are good at judging each option
against a criterion, but bad at reliable arithmetic. The model supplies the
judgement (1-5 scores and weights); Python does the maths and the ranking, so
the numbers in the final memo are always correct and reproducible.

ADK turns this plain function into a tool automatically: the function name,
type hints and docstring become the tool declaration the model sees.
"""

CLOSE_CALL_MARGIN = 0.05  # top two within 5% of the maximum score


def score_options(
    options: list[str],
    criteria: list[str],
    weights: list[float],
    scores: list[list[float]],
) -> dict:
    """Ranks options with a weighted scoring matrix and returns a ready-to-paste table.

    Call this once you have evidence for every option, to turn your 1-5
    judgements into a weighted ranking. Weights do not need to add up to 1;
    they are normalised automatically.

    Args:
        options: Names of the options being compared, e.g. ["Envoy", "HAProxy"].
        criteria: Names of the criteria, e.g. ["Performance", "Operability", "Ecosystem"].
        weights: Importance of each criterion, same order and length as criteria.
            Any positive numbers, e.g. [3, 2, 1].
        scores: One row per option (same order as options), each row holding one
            score from 1 (poor) to 5 (excellent) per criterion (same order as criteria).

    Returns:
        A dict with status, the ranking (best first), each option's weighted
        score out of 5, whether the result is a close call, and a plain-text
        table to include in the answer.
    """
    # --- Validate input, and tell the model exactly what to fix if it's wrong.
    if len(options) < 2:
        return {"status": "error", "message": "Provide at least two options to compare."}
    if not criteria:
        return {"status": "error", "message": "Provide at least one criterion."}
    if len(weights) != len(criteria):
        return {
            "status": "error",
            "message": f"weights has {len(weights)} values but there are {len(criteria)} criteria.",
        }
    if any(w <= 0 for w in weights):
        return {"status": "error", "message": "Every weight must be a positive number."}
    if len(scores) != len(options):
        return {
            "status": "error",
            "message": f"scores has {len(scores)} rows but there are {len(options)} options.",
        }
    for option, row in zip(options, scores):
        if len(row) != len(criteria):
            return {
                "status": "error",
                "message": f"The row for '{option}' has {len(row)} scores; expected {len(criteria)}.",
            }
        if any(s < 1 or s > 5 for s in row):
            return {"status": "error", "message": f"Scores for '{option}' must be between 1 and 5."}

    # --- Weighted score per option, on the same 1-5 scale as the inputs.
    total_weight = sum(weights)
    norm_weights = [w / total_weight for w in weights]
    totals = {
        option: round(sum(s * w for s, w in zip(row, norm_weights)), 2)
        for option, row in zip(options, scores)
    }
    ranking = sorted(totals, key=totals.get, reverse=True)

    margin = totals[ranking[0]] - totals[ranking[1]]
    close_call = margin <= CLOSE_CALL_MARGIN * 5

    return {
        "status": "success",
        "ranking": ranking,
        "weighted_scores": totals,
        "winner": ranking[0],
        "margin": round(margin, 2),
        "close_call": close_call,
        "table": _render_table(options, criteria, norm_weights, scores, totals),
    }


def _render_table(
    options: list[str],
    criteria: list[str],
    norm_weights: list[float],
    scores: list[list[float]],
    totals: dict[str, float],
) -> str:
    """Renders a fixed-width table, readable in Slack code blocks and terminals."""
    header = ["Criterion (weight)"] + options
    rows = [
        [f"{c} ({w:.0%})"] + [f"{scores[i][j]:g}" for i in range(len(options))]
        for j, (c, w) in enumerate(zip(criteria, norm_weights))
    ]
    rows.append(["Weighted score /5"] + [f"{totals[o]:.2f}" for o in options])

    widths = [max(len(r[k]) for r in [header] + rows) for k in range(len(header))]

    def fmt(row: list[str]) -> str:
        return "  ".join(cell.ljust(widths[k]) for k, cell in enumerate(row)).rstrip()

    separator = "  ".join("-" * w for w in widths)
    return "\n".join([fmt(header), separator] + [fmt(r) for r in rows[:-1]] + [separator, fmt(rows[-1])])
