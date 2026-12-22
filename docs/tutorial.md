# Tutorial: from an inventory to a ranked list

This page walks through the pipeline one stage at a time on the bundled example files (`examples/inventory.csv`, `examples/hazard.csv`, `examples/fragility_illustrative.json`). Every code block is executed by `scripts/make_tutorial.py`, which pastes the real output under it, and by the test suite. All numbers are `ILLUSTRATIVE`: they show how the package behaves, not how any real building behaves.

## 1. Load the inventory

`load_inventory` parses the CSV into `koinon_schema.Building` records. Blank cells stay missing; they are never filled with a guess.

```python example
from pathlib import Path

from school_screen.ingest import load_inventory

ing = load_inventory(Path("examples/inventory.csv"))
for b in ing.buildings:
    print(b.id, b.year_built, b.storeys, b.structural_class)
print("warnings:", ing.warnings)
```

Output:

```text
SCH-001 1962 2 {'ILL_CLASS_A': 1.0}
SCH-002 1978 3 None
SCH-003 None 1 None
SCH-004 1995 2 {'ILL_CLASS_C': 1.0}
SCH-005 None None None
warnings: ['SCH-002: missing structural_class', 'SCH-003: missing year_built, structural_class', 'SCH-005: missing latitude, longitude, year_built, storeys, structural_class, floor_area, occupancy_count']
```

## 2. Infer the structural class

A stated class is used as given. When the class is unknown, the result is a probability distribution over the three illustrative classes, so the uncertainty carries forward instead of being hidden.

```python example
from school_screen.typology import infer_typology

for b in ing.buildings[:3]:
    t = infer_typology(b)
    probs = {k: round(v, 2) for k, v in t.probabilities.items()}
    print(b.id, probs, t.provenance.value)
```

Output:

```text
SCH-001 {'ILL_CLASS_A': 1.0} MEASURED
SCH-002 {'ILL_CLASS_A': 0.15, 'ILL_CLASS_B': 0.7, 'ILL_CLASS_C': 0.15} ILLUSTRATIVE
SCH-003 {'ILL_CLASS_A': 0.25, 'ILL_CLASS_B': 0.3, 'ILL_CLASS_C': 0.45} ILLUSTRATIVE
```

## 3. Read the hazard curve and the fragility curves

The hazard file gives annual exceedance rates (1/year) at intensity levels (g); its three rate columns become three epistemic samples. See the [gallery](gallery.md) for a plot of both.

```python example
from school_screen.fragility import FragilityRegistry
from school_screen.hazard import FileHazardSource

haz = FileHazardSource(Path("examples/hazard.csv"))
frag = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))
curve = haz.get_hazard_curve(ing.buildings[0], seed=0)
print("IM levels (g):", curve.im_values)
print("hazard sample rows:", len(curve.rate_samples))
print("damage states:", frag.damage_states)
print("provenance:", curve.provenance.value, frag.provenance.value)
```

Output:

```text
IM levels (g): [0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
hazard sample rows: 3
damage states: ['DS1_MODERATE', 'DS2_EXTENSIVE']
provenance: ASSUMED ILLUSTRATIVE
```

## 4. Compute risk by Monte Carlo

`compute_building_risk` draws a class, a hazard row and fragility parameters, integrates the annual rate, and reports the mean with a 5-95% interval. The seed is an input, so the run is reproducible.

```python example
from school_screen.risk import compute_building_risk

ds = frag.damage_states[-1]
risks = []
for i, b in enumerate(ing.buildings):
    r = compute_building_risk(
        b, infer_typology(b), haz.get_hazard_curve(b, seed=i), frag, n_samples=100, seed=i
    )
    risks.append(r)
    q = r.damage_risks[ds]
    print(f"{b.id}: {q.value:.2e} {q.unit}, 90% [{q.interval[0]:.1e}, {q.interval[1]:.1e}]")
```

Output:

```text
SCH-001: 4.16e-03 1/year, 90% [1.7e-03, 7.5e-03]
SCH-002: 1.55e-03 1/year, 90% [3.8e-04, 4.0e-03]
SCH-003: 1.72e-03 1/year, 90% [2.0e-04, 5.8e-03]
SCH-004: 4.40e-04 1/year, 90% [1.6e-04, 8.6e-04]
SCH-005: 1.70e-03 1/year, 90% [2.3e-04, 5.4e-03]
```

## 5. Rank with uncertainty

Buildings are ordered in every joint draw. The result is a rank interval and the probability of being in the top k, never a bare position.

```python example
from school_screen.rank import rank_buildings

for r in rank_buildings(risks, ds, k=2):
    print(
        f"{r.building_id}: rank {r.rank_interval[0]}-{r.rank_interval[1]}, "
        f"top-2 probability {r.top_k_prob.value:.2f}"
    )
```

Output:

```text
SCH-001: rank 1-2, top-2 probability 0.96
SCH-003: rank 1-5, top-2 probability 0.36
SCH-005: rank 1-5, top-2 probability 0.36
SCH-002: rank 1-5, top-2 probability 0.31
SCH-004: rank 3-5, top-2 probability 0.01
```

## 6. Decide what to measure next

`compute_voi` substitutes hypothetical values for each missing field and measures how much the ranking would move. A large expected impact means measuring that field would resolve the most ordering.

```python example
from school_screen.voi import compute_voi

items = compute_voi(ing.buildings, risks, haz, frag, ds, k=2, n_samples=40, seed=0)
for it in items[:5]:
    print(it.building_id, it.field, f"{it.expected_impact.value:.2f}")
```

Output:

```text
SCH-003 structural_class 0.61
SCH-005 structural_class 0.54
SCH-003 year_built 0.41
SCH-002 structural_class 0.41
SCH-005 year_built 0.14
```

## 7. Write the reports

The CLI does all of the above and writes static HTML plus validated `Assessment` JSON. Every page carries the ILLUSTRATIVE banner.

```python example
import json
import tempfile

from school_screen.cli import main

with tempfile.TemporaryDirectory() as d:
    code = main(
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
    files = sorted(
        str(p.relative_to(d)).replace("\\", "/") for p in Path(d).rglob("*") if p.is_file()
    )
    print("exit code:", code)
    print(files)
    first = json.loads((Path(d) / "assessments.json").read_text(encoding="utf-8"))[0]
    print("assessment keys:", sorted(first)[:6])
```

Output:

```text
exit code: 0
['assessments.json', 'buildings/SCH-001.html', 'buildings/SCH-002.html', 'buildings/SCH-003.html', 'buildings/SCH-004.html', 'buildings/SCH-005.html', 'index.html', 'measure_next.json']
assessment keys: ['building_id', 'content_hash', 'inputs', 'method_name', 'method_version', 'overall_provenance']
```
