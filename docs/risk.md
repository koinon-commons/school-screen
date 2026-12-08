# risk

**Purpose.** Combine a hazard curve, a typology distribution and fragility curves into an annual rate of reaching each damage state, by Monte Carlo over all three uncertain inputs.

**Inputs.** `Building`, `TypologyResult`, `HazardCurve`, `FragilityRegistry`, `n_samples`, `seed`.

**Outputs.** `BuildingRisk` with one `Quantity` per damage state (value, samples, interval; unit 1/yr). The overall provenance is the combination of the inputs, so any `ILLUSTRATIVE` or `SYNTHETIC` input makes the result so. The seed is recorded in the output. See `METHODS.md` for the integral.

```python example
from koinon_schema import Building, Provenance

from school_screen.fragility import FragilityCurve, FragilityRegistry
from school_screen.hazard import HazardCurve
from school_screen.risk import compute_building_risk
from school_screen.typology import TypologyResult

im = [0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
rates = [1e-4 * x**-2.2 for x in im]
haz = HazardCurve(im_values=im, rate_samples=[rates], im_unit="g", provenance=Provenance.ASSUMED)
fc = FragilityCurve(structural_class="C1", damage_state="DS1", median=0.4, beta=0.4)
reg = FragilityRegistry(curves={("C1", "DS1"): fc}, provenance=Provenance.ILLUSTRATIVE)
typ = TypologyResult(probabilities={"C1": 1.0}, provenance=Provenance.MEASURED)
res = compute_building_risk(Building(id="B1"), typ, haz, reg, n_samples=10, seed=1)
assert res.damage_risks["DS1"].value > 0
assert res.overall_provenance == Provenance.ILLUSTRATIVE
```
