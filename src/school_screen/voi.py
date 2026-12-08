"""Value-of-information (VOI) analysis for prioritizing field data collection.

For each missing building field, estimates how much learning it would
change the building's ranking. The impact is a dimensionless score
(unit label "rank_impact"): the shift in top-k probability plus the
reduction in rank-interval width divided by the number of buildings.
Its provenance combines the baseline and hypothetical risk tags, so
`SYNTHETIC` or `ILLUSTRATIVE` inputs propagate. The reported interval is
the range of impact over the hypothetical field values considered; it
reflects which value the field might turn out to take, weighted by the
inferred prior, not measurement error.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from koinon_schema import Building, Location, Provenance, Quantity, combine

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import HazardSource
from school_screen.rank import rank_buildings
from school_screen.risk import BuildingRisk, compute_building_risk
from school_screen.typology import ILLUSTRATIVE_CLASSES, infer_typology


@dataclass(frozen=True)
class MeasureNextItem:
    """One missing field prioritized by expected ranking impact.

    Attributes
    ----------
    building_id : str
        Identifier of the building with the missing field.
    field : str
        Name of the missing field.
    expected_impact : Quantity
        Expected ranking impact, unit "rank_impact" (dimensionless). The
        standard deviation and interval represent the spread across
        hypothetical values of the field.
    provenance : Provenance
        Combined tag of the inputs behind the estimate.
    """

    building_id: str
    field: str
    expected_impact: Quantity
    provenance: Provenance


def _missing_fields_for(b: Building) -> list[str]:
    missing: list[str] = []
    if b.structural_class is None:
        missing.append("structural_class")
    if b.year_built is None:
        missing.append("year_built")
    if b.storeys is None:
        missing.append("storeys")
    if b.floor_area is None:
        missing.append("floor_area")
    if b.occupancy_count is None:
        missing.append("occupancy_count")
    if b.location is None:
        missing.append("location")
    return missing


def _apply_hypothetical(b: Building, field: str, value: object) -> Building:
    data = b.model_dump()
    if field == "structural_class":
        data["structural_class"] = value
    elif field == "year_built":
        data["year_built"] = value
    elif field == "storeys":
        data["storeys"] = value
    elif field == "floor_area":
        assert isinstance(value, (int, float))
        data["floor_area"] = Quantity(
            value=float(value), unit="m2", provenance=Provenance.ASSUMED
        ).model_dump()
    elif field == "occupancy_count":
        assert isinstance(value, (int, float))
        data["occupancy_count"] = Quantity(
            value=float(value), unit="persons", provenance=Provenance.ASSUMED
        ).model_dump()
    elif field == "location":
        data["location"] = Location(
            latitude=0.0, longitude=0.0, precision_m=100.0, provenance=Provenance.ASSUMED
        ).model_dump()
    return Building.model_validate(data)


def compute_voi(
    buildings: list[Building],
    baseline_risks: list[BuildingRisk],
    hazard_source: HazardSource,
    fragility: FragilityRegistry,
    damage_state: str,
    k: int = 3,
    n_samples: int = 100,
    seed: int = 0,
    sources_dir: Path | None = None,
) -> list[MeasureNextItem]:
    """Estimate expected ranking impact of measuring each missing building field.

    Parameters
    ----------
    buildings : list of koinon_schema.Building
        Buildings in the portfolio.
    baseline_risks : list of BuildingRisk
        Current risks (annual probability, 1/year), one per building.
    hazard_source : HazardSource
        Source of hazard curves (rates 1/yr, IM in g).
    fragility : FragilityRegistry
        Fragility curves.
    damage_state : str
        Damage state whose ranking is examined.
    k : int, optional
        Top-k size.
    n_samples : int, optional
        Monte Carlo draws per hypothetical risk.
    seed : int, optional
        Random seed.
    sources_dir : pathlib.Path, optional
        Folder that may hold typology rules.

    Returns
    -------
    list of MeasureNextItem
        Sorted by descending expected impact. Impacts are dimensionless
        ("rank_impact") with a combined provenance tag. The interval
        represents spread over hypothetical field values, not
        measurement error. Fields that do not affect the model get zero
        impact. Empty input gives an empty list.
    """
    if not buildings:
        return []

    base_ranks = {
        r.building_id: r for r in rank_buildings(baseline_risks, damage_state, k=k, seed=seed)
    }
    risk_by_id = {r.building_id: r for r in baseline_risks}
    items: list[MeasureNextItem] = []

    for b_idx, b in enumerate(buildings):
        missing = _missing_fields_for(b)
        if not missing:
            continue
        base_r = base_ranks[b.id]
        base_width = base_r.rank_interval[1] - base_r.rank_interval[0]
        typ = infer_typology(b, sources_dir=sources_dir)

        for field in missing:
            if field == "structural_class":
                candidates: list[tuple[float, object]] = [
                    (prob, {cls: 1.0}) for cls, prob in typ.probabilities.items() if prob > 0.0
                ]
                if not candidates:
                    candidates = [
                        (1.0 / len(ILLUSTRATIVE_CLASSES), {c: 1.0}) for c in ILLUSTRATIVE_CLASSES
                    ]
            elif field == "year_built" and b.structural_class is None:
                candidates = [(0.5, 1960), (0.5, 1995)]
            elif field == "storeys" and b.structural_class is None:
                candidates = [(0.5, 1), (0.5, 4)]
            elif field == "location":
                candidates = [(1.0, None)]
            else:
                # Field does not alter structural typology or hazard in this model.
                items.append(
                    MeasureNextItem(
                        building_id=b.id,
                        field=field,
                        expected_impact=Quantity(
                            value=0.0,
                            unit="rank_impact",
                            provenance=base_r.provenance,
                            std_dev=0.0,
                            interval=(0.0, 0.0),
                            samples=[0.0],
                        ),
                        provenance=base_r.provenance,
                    )
                )
                continue

            impacts: list[float] = []
            weights: list[float] = []
            provs: list[Provenance] = [base_r.provenance]

            for w, val in candidates:
                b_hyp = _apply_hypothetical(b, field, val)
                typ_hyp = infer_typology(b_hyp, sources_dir=sources_dir)
                haz_hyp = hazard_source.get_hazard_curve(b_hyp, seed=seed + b_idx)
                risk_hyp = compute_building_risk(
                    b_hyp,
                    typ_hyp,
                    haz_hyp,
                    fragility,
                    n_samples=n_samples,
                    seed=seed + b_idx,
                )
                provs.append(risk_hyp.overall_provenance)
                alt_risks = [risk_hyp if r.building_id == b.id else r for r in risk_by_id.values()]
                alt_ranks = {
                    r.building_id: r
                    for r in rank_buildings(alt_risks, damage_state, k=k, seed=seed)
                }
                alt_r = alt_ranks[b.id]
                alt_width = alt_r.rank_interval[1] - alt_r.rank_interval[0]
                p_shift = abs(alt_r.top_k_prob.value - base_r.top_k_prob.value)
                width_red = max(0.0, float(base_width - alt_width)) / max(
                    1.0, float(len(buildings))
                )
                impacts.append(p_shift + width_red)
                weights.append(w)

            w_arr = np.asarray(weights, dtype=float)
            w_arr = w_arr / np.sum(w_arr)
            imp_arr = np.asarray(impacts, dtype=float)
            mean_imp = float(np.sum(w_arr * imp_arr))
            std_imp = float(np.sqrt(np.sum(w_arr * (imp_arr - mean_imp) ** 2)))
            prov = combine(provs)
            items.append(
                MeasureNextItem(
                    building_id=b.id,
                    field=field,
                    expected_impact=Quantity(
                        value=mean_imp,
                        unit="rank_impact",
                        provenance=prov,
                        std_dev=std_imp,
                        interval=(float(np.min(imp_arr)), float(np.max(imp_arr))),
                        samples=imp_arr.tolist(),
                    ),
                    provenance=prov,
                )
            )

    items.sort(key=lambda it: (-it.expected_impact.value, it.building_id, it.field))
    return items
