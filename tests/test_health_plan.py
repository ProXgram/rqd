import math

from rqd.health_plan import HealthPlan


def test_estimate_yearly_cost_breakdown():
    plan = HealthPlan(
        name="Silver",
        monthly_premium=400,
        deductible=2000,
        coinsurance=0.2,
        out_of_pocket_max=6000,
        copays={"primary": 25, "specialist": 50, "emergency": 250},
        prescription_costs={"generic": 10, "brand": 40},
    )

    usage = {
        "primary_visits": 4,
        "specialist_visits": 2,
        "emergency_visits": 1,
        "generic_prescriptions": 12,
        "brand_prescriptions": 4,
        "additional_expenses": 3000,
    }

    summary = plan.estimate_yearly_cost(usage)

    assert summary["premium"] == 4800
    assert math.isclose(summary["medical_total"], 2930)
    assert summary["deductible_applied"] == 2000
    assert summary["coinsurance_applied"] == 200
    assert not summary["out_of_pocket_max_reached"]
    assert math.isclose(summary["total_estimated_cost"], 7730)


def test_out_of_pocket_cap_is_respected():
    plan = HealthPlan(
        name="Gold",
        monthly_premium=100,
        deductible=1000,
        coinsurance=0.3,
        out_of_pocket_max=3000,
        copays={"primary": 50},
    )

    usage = {
        "primary_visits": 20,
        "additional_expenses": 10000,
    }

    summary = plan.estimate_yearly_cost(usage)

    assert summary["medical_total"] == 3000
    assert summary["out_of_pocket_max_reached"]
    assert summary["total_estimated_cost"] == plan.yearly_premium() + 3000
    assert summary["coinsurance_applied"] == 1000
