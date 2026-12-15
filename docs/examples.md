# Worked examples

All three examples use the bundled inventory (`examples/inventory.csv`, five invented schools), hazard file and `ILLUSTRATIVE` fragility curves, with 100 Monte Carlo draws. They are run by the test suite, and the output shown was captured from a real run. Run from the repository root.

## 1. Rank a portfolio with uncertainty

```python example
from pathlib import Path

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import FileHazardSource
from school_screen.ingest import load_inventory
from school_screen.rank import rank_buildings
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology

ing = load_inventory(Path("examples/inventory.csv"))
frag = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))
haz = FileHazardSource(Path("examples/hazard.csv"))
risks = [
    compute_building_risk(
        b, infer_typology(b), haz.get_hazard_curve(b, seed=i), frag, n_samples=100, seed=i
    )
    for i, b in enumerate(ing.buildings)
]
ds = frag.damage_states[-1]
print("damage state:", ds)
for r in rank_buildings(risks, ds, k=2):
    q = next(x for x in risks if x.building_id == r.building_id).damage_risks[ds]
    lo, hi = q.interval
    print(
        f"{r.building_id}: P={q.value:.2e}/yr  90% [{lo:.1e}, {hi:.1e}]  "
        f"top-2 prob={r.top_k_prob.value:.2f}  rank {r.rank_interval[0]}-{r.rank_interval[1]}  "
        f"[{r.provenance.value}]"
    )
```

Output:

```text
damage state: DS2_EXTENSIVE
SCH-001: P=4.16e-03/yr  90% [1.7e-03, 7.5e-03]  top-2 prob=0.96  rank 1-2  [ILLUSTRATIVE]
SCH-003: P=1.72e-03/yr  90% [2.0e-04, 5.8e-03]  top-2 prob=0.36  rank 1-5  [ILLUSTRATIVE]
SCH-005: P=1.70e-03/yr  90% [2.3e-04, 5.4e-03]  top-2 prob=0.36  rank 1-5  [ILLUSTRATIVE]
SCH-002: P=1.55e-03/yr  90% [3.8e-04, 4.0e-03]  top-2 prob=0.31  rank 1-5  [ILLUSTRATIVE]
SCH-004: P=4.40e-04/yr  90% [1.6e-04, 8.6e-04]  top-2 prob=0.01  rank 3-5  [ILLUSTRATIVE]
```

SCH-001 has its class, year and storeys recorded, so its rank interval is narrow (1-2). SCH-003 and SCH-005 are missing key fields and their rank intervals span 1-5: the data do not separate them from the top of the list.

## 2. See which measurement narrows the ranking most

```python example
from pathlib import Path

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import FileHazardSource
from school_screen.ingest import load_inventory
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology
from school_screen.voi import compute_voi

ing = load_inventory(Path("examples/inventory.csv"))
frag = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))
haz = FileHazardSource(Path("examples/hazard.csv"))
risks = [
    compute_building_risk(
        b, infer_typology(b), haz.get_hazard_curve(b, seed=i), frag, n_samples=100, seed=i
    )
    for i, b in enumerate(ing.buildings)
]
ds = frag.damage_states[-1]
for item in compute_voi(ing.buildings, risks, haz, frag, ds, k=2, n_samples=40)[:4]:
    print(f"{item.building_id:8s} {item.field:16s} impact={item.expected_impact.value:.2f}")
```

Output:

```text
SCH-003  structural_class impact=0.61
SCH-005  structural_class impact=0.54
SCH-003  year_built       impact=0.41
SCH-002  structural_class impact=0.41
```

Structural class for SCH-003 is the most valuable missing field: knowing it changes that building's ranking most.

## 3. Measure it and watch the interval shrink

```python example
from pathlib import Path

from koinon_schema import Provenance

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import FileHazardSource
from school_screen.ingest import load_inventory
from school_screen.rank import rank_buildings
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology

ing = load_inventory(Path("examples/inventory.csv"))
frag = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))
haz = FileHazardSource(Path("examples/hazard.csv"))
ds = frag.damage_states[-1]


def intervals(buildings):
    risks = [
        compute_building_risk(
            b, infer_typology(b), haz.get_hazard_curve(b, seed=i), frag, n_samples=100, seed=i
        )
        for i, b in enumerate(buildings)
    ]
    return {r.building_id: r.rank_interval for r in rank_buildings(risks, ds, k=2)}


before = intervals(ing.buildings)
updated = []
for b in ing.buildings:
    if b.id == "SCH-003":
        data = b.model_dump()
        data["structural_class"] = {"ILL_CLASS_B": 1.0}
        data["field_provenance"] = {"structural_class": Provenance.SYNTHETIC.value}
        b = type(b).model_validate(data)
    updated.append(b)
after = intervals(updated)
print("rank interval before:", before["SCH-003"], "after:", after["SCH-003"])
```

Output:

```text
rank interval before: (1, 5) after: (2, 4)
```

The class value here is invented (`SYNTHETIC`), so the result only illustrates the mechanism. The [gallery](gallery.md) GIF shows the same effect across a 16-building synthetic district.

## 4. Command line

```bash
uv run school-screen run examples/inventory.csv --hazard examples/hazard.csv --out out/
```

writes `out/index.html` (district summary), one page per building, and `Assessment` JSON records, each carrying its provenance tag and the banner for `ILLUSTRATIVE` inputs.
