# Architecture

`school-screen` is a small linear pipeline. Each stage is one module in `src/school_screen/`, takes plain data in and returns frozen dataclasses or `koinon_schema` records out. There is no global state, no network access and no database; the only side effects are reading input files and, in `report`, writing the output directory.

## Data flow

```text
inventory.csv / .geojson
        |
     ingest ---------> IngestResult (Building records, missing_fields, warnings)
        |
    typology --------> TypologyResult (class -> probability, provenance)
        |
 hazard source ------> HazardCurve (IM levels in g, rows of exceedance rates in 1/yr)
        |
 fragility registry -> FragilityCurve per (class, damage state)
        |
      risk ----------> BuildingRisk (annual probability per damage state, samples, 5-95% interval)
        |
      rank ----------> BuildingRank (rank interval, median rank, top-k probability)
        |
       voi ----------> MeasureNextItem (expected rank impact per missing field)
        |
     report ---------> index.html, buildings/<id>.html, assessments.json, measure_next.json
```

`cli.run_screening` wires these together in exactly this order; the [tutorial](tutorial.ipynb) does the same by hand.

## Module responsibilities

| Module | Responsibility | Key types |
|---|---|---|
| `ingest` | Parse CSV or GeoJSON into `Building` records; keep missing fields missing; tag field provenance | `IngestResult`, `load_inventory` |
| `typology` | Turn year, storeys or a stated class into a class probability distribution | `TypologyResult`, `infer_typology` |
| `hazard` | Hazard curves with epistemic sample rows; file reader; synthetic generator | `HazardCurve`, `HazardSource`, `FileHazardSource`, `SyntheticHazardSource` |
| `fragility` | Lognormal fragility curves and a registry loaded from JSON | `FragilityCurve`, `FragilityRegistry` |
| `risk` | Annual rate integral and Monte Carlo over class, hazard row and fragility parameters | `BuildingRisk`, `compute_building_risk`, `integrate_annual_rate` |
| `rank` | Per-draw ordering, rank intervals, top-k probabilities | `BuildingRank`, `rank_buildings` |
| `voi` | Expected rank impact of measuring each missing field | `MeasureNextItem`, `compute_voi` |
| `report` | Build validated `Assessment` records and static HTML | `build_assessments`, `write_reports` |
| `cli` | `school-screen run` | `run_screening`, `main` |
| `eqhazard_adapter` | Interface stub for a future hazard backend | `get_eqhazard_curve` |

## Design rules that shape the code

- **Uncertainty is never dropped.** Every risk is a `Quantity` with samples and an interval; every rank is an interval plus a probability. There is no function that returns a bare score.
- **Missing stays missing.** Ingest never imputes. A missing structural class becomes a probability distribution in `typology`, which widens rank intervals rather than narrowing them (tested as criterion K4).
- **Provenance propagates.** `koinon_schema.combine` merges the tags of every input. If any input is `SYNTHETIC` or `ILLUSTRATIVE`, so is the output, and `report` prints a banner on every page.
- **Seeds are inputs.** The seed is recorded in `BuildingRisk` and in the assessment, and the same seed reproduces the run.
- **No verdicts.** A test scans the source for safety-verdict phrases. Pages say the results prioritise inspection.
- **Pluggable hazard.** Anything implementing the `HazardSource` protocol (one method, `get_hazard_curve(building, seed)`) can feed the pipeline. See [how-to](howto.md).

## Dependencies

`koinon-schema` (shared data contracts), NumPy, SciPy and Pydantic. See [DEPENDENCIES](DEPENDENCIES.md). The docs and figure toolchain is not a runtime dependency.

## Design notes

Choices that are not obvious from the code are collected in [Design notes](design-notes.md).
