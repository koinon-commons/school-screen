# hazard

**Purpose.** Supply annual exceedance-rate curves as ensembles of samples. Defines the `HazardSource` protocol so no methods package is imported in core code.

**Inputs.** `FileHazardSource(path)` reads a CSV or JSON of intensity measure `im` (in g) against rate percentiles or samples. `SyntheticHazardSource(n_samples)` generates a seeded curve family.

**Outputs.** `HazardCurve(im_values, rate_samples, im_unit, provenance, seed)`. Each row of `rate_samples` is one plausible curve (units: 1/yr); the spread across rows is epistemic uncertainty in the hazard. File sources are tagged `ASSUMED` by default; the synthetic source is `SYNTHETIC`.

```python example
from koinon_schema import Building

from school_screen.hazard import SyntheticHazardSource

curve = SyntheticHazardSource(n_samples=8).get_hazard_curve(Building(id="B1"), seed=1)
assert curve.provenance.value == "SYNTHETIC"
assert len(curve.rate_samples) == 8
```
