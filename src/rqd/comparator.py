"""Plan comparison utilities."""

from __future__ import annotations

from typing import Iterable, List, Mapping, Sequence

from .health_plan import HealthPlan


def _coerce_plan(plan: HealthPlan | Mapping[str, object]) -> HealthPlan:
    if isinstance(plan, HealthPlan):
        return plan
    if not isinstance(plan, Mapping):  # pragma: no cover - defensive
        raise TypeError(f"Unsupported plan type: {type(plan)!r}")
    return HealthPlan.from_dict(plan)


def compare_plans(
    plans: Iterable[HealthPlan | Mapping[str, object]],
    usage_profile: Mapping[str, float],
) -> List[dict]:
    """Compare a collection of health plans for the given usage profile."""

    summaries = []
    for plan in plans:
        coerced = _coerce_plan(plan)
        plan_summary = coerced.estimate_yearly_cost(usage_profile)
        summaries.append(plan_summary)

    summaries.sort(key=lambda item: item["total_estimated_cost"])
    if not summaries:
        return []

    best_cost = summaries[0]["total_estimated_cost"]
    for index, summary in enumerate(summaries, start=1):
        summary["rank"] = index
        summary["difference_from_best"] = summary["total_estimated_cost"] - best_cost

    return summaries


def summarize_comparison(table: Sequence[dict]) -> str:
    """Render a human-readable comparison table for CLI output."""

    if not table:
        return "No plans to compare."

    headers = (
        "Rank",
        "Plan",
        "Total Cost",
        "Premium",
        "Medical",
        "Δ Best",
    )
    column_widths = [len(header) for header in headers]
    rows = []
    for row in table:
        formatted = (
            str(row.get("rank", "")),
            row.get("plan", ""),
            f"${row['total_estimated_cost']:.2f}",
            f"${row['premium']:.2f}",
            f"${row['medical_total']:.2f}",
            f"${row['difference_from_best']:.2f}",
        )
        column_widths = [max(current, len(value)) for current, value in zip(column_widths, formatted)]
        rows.append(formatted)

    def format_row(values: Sequence[str]) -> str:
        return "  ".join(value.ljust(width) for value, width in zip(values, column_widths))

    lines = [format_row(headers), format_row(("-" * width for width in column_widths))]
    for row in rows:
        lines.append(format_row(row))
    return "\n".join(lines)
