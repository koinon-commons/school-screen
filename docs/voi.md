# voi

**Purpose.** Produce the "measure next" list: which missing inventory field, on which building, would most change the ranking if measured.

**Inputs.** Buildings, baseline `BuildingRisk` list, a `HazardSource`, a `FragilityRegistry`, a damage state, `k`, `n_samples`, `seed`.

**Outputs.** A list of `MeasureNextItem(building_id, field, expected_impact, provenance)` sorted by `expected_impact`, a `Quantity` whose interval reflects spread over the hypothetical values tried for the field. It prioritises where an engineer's measurement is most informative; it is not an assessment of the building.

```python example
import json
import tempfile
from pathlib import Path

from school_screen.cli import main

with tempfile.TemporaryDirectory() as d:
    rc = main(
        [
            "run",
            "examples/inventory.csv",
            "--hazard",
            "examples/hazard.csv",
            "--out",
            d,
            "--samples",
            "40",
        ]
    )
    assert rc == 0
    items = json.loads((Path(d) / "measure_next.json").read_text(encoding="utf-8"))
    assert len(items) > 0
```
