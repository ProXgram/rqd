from pathlib import Path

from rqd.summary_parser import parse_summary_file, parse_summary_of_benefits


def test_parse_summary_of_benefits_extracts_values():
    text = """
    Plan Name: Platinum Plus
    Monthly Premium: $500
    Annual Deductible: $2,000
    Coinsurance: 20%
    Out-of-Pocket Maximum: $5,000
    Primary Copay: $25
    Generic RX: $10
    """
    plan = parse_summary_of_benefits(text)

    assert plan.name == "Platinum Plus"
    assert plan.monthly_premium == 500
    assert plan.deductible == 2000
    assert plan.coinsurance == 0.2
    assert plan.out_of_pocket_max == 5000
    assert plan.copays["primary"] == 25
    assert plan.prescription_costs["generic"] == 10


def test_parse_summary_file_round_trip(tmp_path: Path):
    sob_path = Path(__file__).parent / "data" / "sample_sob.txt"
    plan = parse_summary_file(str(sob_path))

    assert plan.name == "Bronze Saver"
    assert plan.coinsurance == 0.30
    assert plan.copays["primary"] == 35
