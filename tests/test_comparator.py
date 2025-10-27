from rqd.comparator import compare_plans, summarize_comparison
from rqd.health_plan import HealthPlan


def _plan(name: str, premium: float) -> HealthPlan:
    return HealthPlan(
        name=name,
        monthly_premium=premium,
        deductible=1000,
        coinsurance=0.2,
        out_of_pocket_max=5000,
        copays={"primary": 20},
    )


def test_compare_plans_sorted_by_total_cost():
    usage = {"primary_visits": 2, "additional_expenses": 500}
    plans = [_plan("A", 300), _plan("B", 200)]

    table = compare_plans(plans, usage)

    assert [row["plan"] for row in table] == ["B", "A"]
    assert table[0]["rank"] == 1
    assert table[1]["difference_from_best"] > 0


def test_summarize_comparison_table_formatting():
    usage = {"primary_visits": 1}
    table = compare_plans([_plan("Alpha", 200)], usage)
    rendered = summarize_comparison(table)

    assert "Alpha" in rendered
    assert "Rank" in rendered.splitlines()[0]
