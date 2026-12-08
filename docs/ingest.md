# ingest

**Purpose.** Load a building inventory CSV or JSON into `koinon_schema.Building` records without dropping incomplete rows.

**Inputs.** A path to a CSV or JSON file with columns `id, latitude, longitude, year_built, storeys, structural_class, floor_area, occupancy_count`. Blank cells are missing, not zero.

**Outputs.** `IngestResult` with `buildings`, `missing_fields` (building id to list of missing field names) and `warnings`. Provenance of loaded fields is `MEASURED` as supplied by the owner; missing fields stay `None` and are never filled here. There is no numeric uncertainty at this stage; missingness is carried forward to `rank` and `voi`.

```python example
from pathlib import Path

from school_screen.ingest import load_inventory

res = load_inventory(Path("examples/inventory.csv"))
assert len(res.buildings) >= 4
assert "SCH-003" in res.missing_fields
```
