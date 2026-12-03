"""Tests for value-of-information prioritization."""

from pathlib import Path

from koinon_schema import Building

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import SyntheticHazardSource
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology
from school_screen.voi import compute_voi


def test_voi_ranks_class_determining_field_above_no_effect_field() -> None:
    ex = Path(__file__).resolve().parent.parent / "examples" / "fragility_illustrative.json"
    reg = FragilityRegistry.from_json(ex)
    haz_src = SyntheticHazardSource(n_samples=16)

    buildings = [
        Building(id="B1", year_built=1965, storeys=2),  # missing structural_class, floor_area
        Building(id="B2", structural_class={"ILL_CLASS_B": 1.0}),
    ]
    risks = [
        compute_building_risk(
            b,
            infer_typology(b),
            haz_src.get_hazard_curve(b, seed=10 + i),
            reg,
            n_samples=80,
            seed=10 + i,
        )
        for i, b in enumerate(buildings)
    ]
    items = compute_voi(
        buildings, risks, haz_src, reg, damage_state="DS2_EXTENSIVE", k=1, n_samples=80, seed=10
    )
    b1_fields = [it.field for it in items if it.building_id == "B1"]
    assert b1_fields.index("structural_class") < b1_fields.index("floor_area")
