"""Tests for portfolio ranking."""

from koinon_schema import Provenance, Quantity

from school_screen.rank import rank_buildings
from school_screen.risk import BuildingRisk


def test_identical_buildings_have_equal_top_k_prob() -> None:
    n = 4
    k = 2
    risks = [
        BuildingRisk(
            building_id=f"B{i}",
            damage_risks={
                "DS1": Quantity(
                    value=0.01,
                    unit="1/year",
                    provenance=Provenance.SYNTHETIC,
                    samples=[0.01] * 400,
                )
            },
            overall_provenance=Provenance.SYNTHETIC,
            seed=i,
        )
        for i in range(n)
    ]
    ranked = rank_buildings(risks, damage_state="DS1", k=k, seed=99)
    for item in ranked:
        assert abs(item.top_k_prob.value - (k / n)) < 0.08
