"""Core data structures for RQD health plan modeling."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Mapping, MutableMapping, Optional


@dataclass(slots=True)
class HealthPlan:
    """Represents a health insurance plan with core cost parameters.

    The calculator is intentionally simplified but captures the pieces that most
    consumers evaluate: premiums, copays, coinsurance, deductible, and the
    out-of-pocket maximum.
    """

    name: str
    monthly_premium: float
    deductible: float
    coinsurance: float
    out_of_pocket_max: float
    copays: MutableMapping[str, float] = field(default_factory=dict)
    prescription_costs: MutableMapping[str, float] = field(default_factory=dict)
    notes: Optional[str] = None

    def yearly_premium(self) -> float:
        """Return the annual premium contribution."""

        return self.monthly_premium * 12

    def estimate_yearly_cost(self, usage: Mapping[str, float]) -> Dict[str, object]:
        """Estimate yearly patient spending for the provided usage profile.

        Parameters
        ----------
        usage:
            A mapping describing expected utilization. Supported keys:
            ``primary_visits``, ``specialist_visits``, ``emergency_visits``,
            ``generic_prescriptions``, ``brand_prescriptions``,
            ``specialty_prescriptions``, ``urgent_care_visits``, and
            ``additional_expenses`` (amount billed that is subject to
            deductible/coinsurance).

        Returns
        -------
        dict
            A dictionary with line-item breakdown of the premium, medical
            spending, and final total cost after applying the out-of-pocket
            maximum.
        """

        breakdown: Dict[str, Dict[str, float]] = {}
        premium_total = self.yearly_premium()
        deductible_remaining = max(self.deductible, 0)
        oop_remaining = max(self.out_of_pocket_max, 0)
        medical_total = 0.0
        deductible_applied = 0.0
        coinsurance_applied = 0.0

        def apply_to_oop(amount: float, label: str) -> float:
            nonlocal oop_remaining, medical_total
            if amount <= 0 or oop_remaining <= 0:
                paid = 0.0
            else:
                paid = min(amount, oop_remaining)
                oop_remaining -= paid
            medical_total += paid
            breakdown[label] = {
                "patient_cost": paid,
                "nominal_cost": amount,
            }
            return paid

        def handle_copay(label: str, count_key: str, table: Mapping[str, float]) -> None:
            quantity = float(usage.get(count_key, 0) or 0)
            if quantity <= 0:
                return
            unit_cost = float(table.get(label, 0))
            apply_to_oop(unit_cost * quantity, label)
            breakdown[label]["quantity"] = quantity
            breakdown[label]["unit_cost"] = unit_cost

        copay_categories = {
            "primary": "primary_visits",
            "specialist": "specialist_visits",
            "emergency": "emergency_visits",
            "urgent_care": "urgent_care_visits",
        }
        for label, key in copay_categories.items():
            handle_copay(label, key, self.copays)

        prescription_categories = {
            "generic": "generic_prescriptions",
            "brand": "brand_prescriptions",
            "specialty": "specialty_prescriptions",
        }
        for label, key in prescription_categories.items():
            handle_copay(label, key, self.prescription_costs)

        # Expenses that flow through the deductible/coinsurance.
        additional_expenses = float(usage.get("additional_expenses", 0) or 0)
        if additional_expenses > 0 and oop_remaining > 0:
            # Deductible portion
            deductible_paid = min(additional_expenses, deductible_remaining, oop_remaining)
            if deductible_paid:
                deductible_remaining -= deductible_paid
                additional_expenses -= deductible_paid
                deductible_applied += deductible_paid
                apply_to_oop(deductible_paid, "deductible")

        if additional_expenses > 0 and oop_remaining > 0:
            # Coinsurance on the remaining allowed expenses.
            coinsurance_charge = additional_expenses * max(self.coinsurance, 0)
            coinsurance_paid = min(coinsurance_charge, oop_remaining)
            coinsurance_applied += coinsurance_paid
            apply_to_oop(coinsurance_charge, "coinsurance")

        total_cost = premium_total + medical_total

        return {
            "plan": self.name,
            "premium": premium_total,
            "medical": breakdown,
            "deductible_applied": deductible_applied,
            "coinsurance_applied": coinsurance_applied,
            "out_of_pocket_max_reached": oop_remaining <= 0,
            "medical_total": medical_total,
            "total_estimated_cost": total_cost,
        }

    def to_dict(self) -> Dict[str, object]:
        """Serialize the plan configuration to a mapping."""

        return {
            "name": self.name,
            "monthly_premium": self.monthly_premium,
            "deductible": self.deductible,
            "coinsurance": self.coinsurance,
            "out_of_pocket_max": self.out_of_pocket_max,
            "copays": dict(self.copays),
            "prescription_costs": dict(self.prescription_costs),
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "HealthPlan":
        """Construct a :class:`HealthPlan` from a mapping."""

        return cls(
            name=str(data["name"]),
            monthly_premium=float(data.get("monthly_premium", 0) or 0),
            deductible=float(data.get("deductible", 0) or 0),
            coinsurance=float(data.get("coinsurance", 0) or 0),
            out_of_pocket_max=float(data.get("out_of_pocket_max", 0) or 0),
            copays=dict(data.get("copays", {}) or {}),
            prescription_costs=dict(data.get("prescription_costs", {}) or {}),
            notes=data.get("notes"),
        )

    def update(self, **changes: object) -> "HealthPlan":
        """Return a copy of the plan with the specified fields replaced."""

        data = self.to_dict()
        data.update(changes)
        return HealthPlan.from_dict(data)

    def __repr__(self) -> str:  # pragma: no cover - dataclass repr is fine but this is clearer for debugging.
        return (
            "HealthPlan(name={name!r}, monthly_premium={monthly_premium!r}, "
            "deductible={deductible!r}, coinsurance={coinsurance!r}, "
            "out_of_pocket_max={out_of_pocket_max!r})".format(
                name=self.name,
                monthly_premium=self.monthly_premium,
                deductible=self.deductible,
                coinsurance=self.coinsurance,
                out_of_pocket_max=self.out_of_pocket_max,
            )
        )
