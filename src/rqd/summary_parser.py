"""Parsing helpers for Summary of Benefits documents."""

from __future__ import annotations

import re
from typing import Dict

from .health_plan import HealthPlan

_MONEY_RE = re.compile(r"([-+]?\d+(?:\.\d+)?)")
_PERCENT_RE = re.compile(r"([-+]?\d+(?:\.\d+)?)%")


def _parse_money(value: str) -> float:
    match = _MONEY_RE.search(value.replace(",", ""))
    return float(match.group(1)) if match else 0.0


def _parse_percentage(value: str) -> float:
    match = _PERCENT_RE.search(value)
    if match:
        return float(match.group(1)) / 100
    # Fall back to interpreting it as a decimal like 0.2
    money = _parse_money(value)
    return money / 100 if money > 1 else money


_FIELD_ALIASES: Dict[str, str] = {
    "plan name": "name",
    "monthly premium": "monthly_premium",
    "annual deductible": "deductible",
    "deductible": "deductible",
    "coinsurance": "coinsurance",
    "coinsurance rate": "coinsurance",
    "out-of-pocket maximum": "out_of_pocket_max",
    "out of pocket maximum": "out_of_pocket_max",
    "oop max": "out_of_pocket_max",
    "notes": "notes",
}

_COPAY_ALIASES: Dict[str, str] = {
    "primary care visit": "primary",
    "primary care": "primary",
    "primary copay": "primary",
    "specialist visit": "specialist",
    "specialist copay": "specialist",
    "emergency room": "emergency",
    "emergency visit": "emergency",
    "urgent care": "urgent_care",
}

_RX_ALIASES: Dict[str, str] = {
    "generic drugs": "generic",
    "generic rx": "generic",
    "brand drugs": "brand",
    "brand rx": "brand",
    "specialty drugs": "specialty",
}


def parse_summary_of_benefits(text: str | bytes) -> HealthPlan:
    """Parse a simplified Summary of Benefits into a :class:`HealthPlan`."""

    if isinstance(text, bytes):
        text = text.decode("utf-8", "ignore")

    data: Dict[str, object] = {
        "name": "Unknown Plan",
        "monthly_premium": 0.0,
        "deductible": 0.0,
        "coinsurance": 0.0,
        "out_of_pocket_max": 0.0,
        "copays": {},
        "prescription_costs": {},
    }

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition(":")
        if not _:
            continue
        normalized_key = key.strip().lower()
        value = value.strip()
        if not value:
            continue
        if normalized_key in _FIELD_ALIASES:
            field = _FIELD_ALIASES[normalized_key]
            if field in {"monthly_premium", "deductible", "out_of_pocket_max"}:
                data[field] = _parse_money(value)
            elif field == "coinsurance":
                data[field] = _parse_percentage(value)
            else:
                data[field] = value
            continue
        if normalized_key in _COPAY_ALIASES:
            label = _COPAY_ALIASES[normalized_key]
            data["copays"][label] = _parse_money(value)
            continue
        if normalized_key in _RX_ALIASES:
            label = _RX_ALIASES[normalized_key]
            data["prescription_costs"][label] = _parse_money(value)
            continue

    return HealthPlan.from_dict(data)


def parse_summary_file(path: str) -> HealthPlan:
    """Load and parse a Summary of Benefits file."""

    with open(path, "r", encoding="utf-8") as handle:
        return parse_summary_of_benefits(handle.read())
