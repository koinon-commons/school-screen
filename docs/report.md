# report

**Purpose.** Convert risks and ranks into validated `koinon_schema.Assessment` records and write static HTML plus JSON outputs. (This is the module page for `src/school_screen/report.py`, a required docs page, not a findings report.)

**Inputs.** `BuildingRisk` and `BuildingRank` lists, the measure-next items, missing-field map, ingest warnings.

**Outputs.** `index.html`, `buildings/<id>.html`, `assessments.json`, `measure_next.json`. Every `Quantity` keeps its interval. If any input is `SYNTHETIC` or `ILLUSTRATIVE`, every page opens with a visible banner stating so. Pages state that results are for prioritising inspection by an engineer and carry no verdict.

```python example
import json
import tempfile
from pathlib import Path

from koinon_schema import Assessment

from school_screen.cli import main

with tempfile.TemporaryDirectory() as d:
    assert (
        main(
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
        == 0
    )
    html = (Path(d) / "index.html").read_text(encoding="utf-8")
    assert "ILLUSTRATIVE" in html
    for item in json.loads((Path(d) / "assessments.json").read_text(encoding="utf-8")):
        Assessment.model_validate(item)
```
