# rank

**Purpose.** Rank buildings by damage-state risk, carrying uncertainty through to the ranking itself.

**Inputs.** A list of `BuildingRisk`, a damage-state name, `k`, and a `seed`.

**Outputs.** One `BuildingRank` per building: `top_k_prob` (a `Quantity`, probability that the building is among the `k` highest-risk buildings), `rank_interval` (5th to 95th percentile of rank, 1 is highest risk), `median_rank`, and provenance inherited from the risks. A rank is never reported as a bare number. The interval represents the spread of rank over joint Monte Carlo draws.

```python example
from koinon_schema import Building, Provenance

from school_screen.fragility import FragilityCurve, FragilityRegistry
from school_screen.hazard import HazardCurve
from school_screen.rank import rank_buildings
from school_screen.risk import compute_building_risk
from school_screen.typology import TypologyResult

im = [0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
rates = [1e-4 * x**-2.2 for x in im]
haz = HazardCurve(im_values=im, rate_samples=[rates], im_unit="g", provenance=Provenance.ASSUMED)
typ = TypologyResult(probabilities={"C1": 1.0}, provenance=Provenance.MEASURED)
risks = []
for bid, median in (("B1", 0.3), ("B2", 0.9)):
    fc = FragilityCurve(structural_class="C1", damage_state="DS1", median=median, beta=0.4)
    reg = FragilityRegistry(curves={("C1", "DS1"): fc}, provenance=Provenance.ILLUSTRATIVE)
    risks.append(compute_building_risk(Building(id=bid), typ, haz, reg, n_samples=20, seed=1))
ranks = {r.building_id: r for r in rank_buildings(risks, "DS1", k=1, seed=0)}
assert ranks["B1"].rank_interval[0] == 1
assert ranks["B1"].top_k_prob.value > ranks["B2"].top_k_prob.value
```
