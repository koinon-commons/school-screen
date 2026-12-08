# cli

**Purpose.** Command-line entry point `school-screen run`, which runs ingest, typology, hazard, risk, rank, voi and report offline.

**Inputs.** `school-screen run INVENTORY --hazard HAZARD.csv --out DIR [--fragility FILE] [--top-k N] [--samples N] [--seed N]`. Without `--hazard` the synthetic hazard source is used and everything is tagged `SYNTHETIC`.

**Outputs.** Exit code 0 and the files described in `report.md`. The seed is part of the output record; the same seed gives identical results.

```python example
import tempfile
from pathlib import Path

from school_screen.cli import main

with tempfile.TemporaryDirectory() as d:
    assert main(["run", "examples/inventory.csv", "--out", d, "--samples", "30"]) == 0
    assert (Path(d) / "index.html").exists()
```
