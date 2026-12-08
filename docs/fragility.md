# fragility

**Purpose.** Lognormal fragility curves per structural class and damage state, and a registry that loads them from JSON.

**Inputs.** `FragilityRegistry.from_json(path)`; the bundled `examples/fragility_illustrative.json` is tagged `ILLUSTRATIVE`.

**Outputs.** `FragilityCurve.evaluate(im)` returns the probability (dimensionless) that the damage state is reached or exceeded at intensity `im` (g). `median_log_std` and `beta_std` describe uncertainty in the parameters and are sampled by `risk`. Provenance is that of the registry.

```python example
from pathlib import Path

import numpy as np

from school_screen.fragility import FragilityCurve, FragilityRegistry

reg = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))
assert reg.provenance.value == "ILLUSTRATIVE"
curve = FragilityCurve(structural_class="C", damage_state="DS1", median=0.4, beta=0.5)
p = curve.evaluate(np.array([0.4]))
assert abs(float(p[0]) - 0.5) < 1e-12
```
