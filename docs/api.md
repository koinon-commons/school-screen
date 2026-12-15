# API reference

Generated from the docstrings by `scripts/make_api_docs.py`. Every quantity carries a unit, an interval where one exists, and a provenance tag.

## `school_screen.ingest`

Inventory ingestion from CSV and GeoJSON into Building records.

### `IngestResult`

```python
class IngestResult(buildings: 'list[Building]', missing_fields: 'dict[str, list[str]]' = <factory>, warnings: 'list[str]' = <factory>) -> None
```

```text
Result of loading an inventory file without dropping incomplete rows.

Attributes
----------
buildings : list of koinon_schema.Building
    One record per input row, in file order, with per-field
    provenance as described in the module docstring.
missing_fields : dict
    Building id to the list of tracked field names that were absent.
warnings : list of str
    One human-readable line per building with missing fields.
```

### `load_inventory`

```python
def load_inventory(path: 'Path') -> 'IngestResult'
```

```text
Load buildings from a CSV or GeoJSON file, reporting every missing field.

Parameters
----------
path : pathlib.Path
    CSV, GeoJSON or JSON file. Coordinates in decimal degrees,
    ``precision_m`` in metres, ``floor_area`` in m2,
    ``occupancy_count`` in persons.

Returns
-------
IngestResult
    Buildings tagged per field: `MEASURED` for location and floor
    area, `ASSUMED` for occupancy count. Location precision
    (metres, default 10) represents coordinate uncertainty. Missing
    values are reported, never imputed.

Raises
------
ValueError
    If the file format is unsupported or a row has no ``id``.
```

## `school_screen.typology`

Structural typology inference with explicit illustrative fallback.

### `TypologyResult`

```python
class TypologyResult(probabilities: 'dict[str, float]', provenance: 'Provenance') -> None
```

```text
Inferred structural class distribution and its provenance.

Attributes
----------
probabilities : dict
    Structural class label to probability (dimensionless, in [0, 1]).
    The distribution itself represents uncertainty about which class
    the building belongs to.
provenance : Provenance
    Provenance tag of the distribution.
```

### `infer_typology`

```python
def infer_typology(building: 'Building', sources_dir: 'Path | None' = None) -> 'TypologyResult'
```

```text
Infer structural class probabilities from building attributes.

Uses `sources/typology_rules.json` if present; otherwise uses three
illustrative classes tagged Provenance.ILLUSTRATIVE.

Parameters
----------
building : koinon_schema.Building
    Building with optional ``year_built`` (calendar year),
    ``storeys`` (count) and ``structural_class``.
sources_dir : pathlib.Path, optional
    Folder that may hold ``typology_rules.json``.

Returns
-------
TypologyResult
    Class probabilities (dimensionless). Provenance is the recorded
    field tag when the building already has a class, `ASSUMED` for a
    rules file, otherwise `ILLUSTRATIVE`. The spread of the
    distribution is the uncertainty over class; a supplied class is
    returned as given.
```

## `school_screen.hazard`

Hazard curve protocol and file/synthetic implementations.

### `FileHazardSource`

```python
class FileHazardSource(path: 'Path', provenance: 'Provenance' = <Provenance.ASSUMED: 'ASSUMED'>) -> 'None'
```

```text
Load a hazard curve from a user-supplied CSV or JSON file.

Parameters
----------
path : pathlib.Path
    CSV (columns ``im`` and ``rate`` or ``rate_*``) or JSON file.
    IM in g unless the JSON names another ``im_unit``; rates in 1/yr.
provenance : Provenance, optional
    Tag applied when the file carries none; defaults to `ASSUMED`.
```

### `HazardCurve`

```python
class HazardCurve(im_values: 'list[float]', rate_samples: 'list[list[float]]', im_unit: 'str', provenance: 'Provenance', seed: 'int | None' = None) -> None
```

```text
Seismic hazard curve: annual exceedance rate vs intensity measure with uncertainty.

Attributes
----------
im_values : list of float
    Strictly increasing intensity measure levels, in ``im_unit``.
rate_samples : list of list of float
    One row per sample; each row gives annual exceedance rates (1/yr)
    at ``im_values``. The spread across rows represents epistemic
    uncertainty in the hazard model, not year-to-year variability.
im_unit : str
    Unit of the intensity measure, normally ``"g"``.
provenance : Provenance
    Provenance tag of the rates.
seed : int, optional
    Seed used to generate the samples, when they were generated.
```

### `HazardSource`

```python
class HazardSource(*args, **kwargs)
```

```text
Protocol for obtaining a seismic hazard curve for a building.
```

### `SyntheticHazardSource`

```python
class SyntheticHazardSource(n_samples: 'int' = 32) -> 'None'
```

```text
Generate seeded synthetic hazard curves for tests and demos.

Parameters
----------
n_samples : int, optional
    Number of rate samples per curve.
```

## `school_screen.fragility`

Lognormal fragility curve registry and evaluation.

### `FragilityCurve`

```python
class FragilityCurve(structural_class: 'str', damage_state: 'str', median: 'float', beta: 'float', median_log_std: 'float' = 0.0, beta_std: 'float' = 0.0, provenance: 'Provenance' = <Provenance.ILLUSTRATIVE: 'ILLUSTRATIVE'>) -> None
```

```text
Lognormal fragility parameters for one structural class and damage state.

Attributes
----------
structural_class : str
    Structural class label (dimensionless identifier).
damage_state : str
    Damage state label (dimensionless identifier).
median : float
    Median intensity at which the damage state is reached, in IM units
    (normally g). Provenance: the curve's ``provenance`` field.
beta : float
    Lognormal standard deviation of the capacity (natural-log units,
    dimensionless). Aleatory spread of the curve.
median_log_std : float
    Epistemic standard deviation of ln(median), dimensionless. Zero
    means no parameter uncertainty was supplied.
beta_std : float
    Epistemic standard deviation of ``beta``, dimensionless.
provenance : Provenance
    Provenance tag of all parameters; defaults to `ILLUSTRATIVE`.
```

### `FragilityRegistry`

```python
class FragilityRegistry(curves: 'dict[tuple[str, str], FragilityCurve]', provenance: 'Provenance') -> None
```

```text
Collection of fragility curves keyed by (structural_class, damage_state).

Attributes
----------
curves : dict
    Mapping from (structural class, damage state) to curve.
provenance : Provenance
    Provenance tag of the registry as a whole; individual curves may
    carry their own tag.
```

## `school_screen.risk`

Seismic risk integration with seeded Monte Carlo uncertainty propagation.

### `BuildingRisk`

```python
class BuildingRisk(building_id: 'str', damage_risks: 'dict[str, Quantity]', overall_provenance: 'Provenance', seed: 'int') -> None
```

```text
Annual damage-state risk quantities for one building.

Attributes
----------
building_id : str
    Identifier of the building.
damage_risks : dict
    Damage state to `Quantity`: annual probability, unit "1/year",
    with Monte Carlo samples, standard deviation and a 5%-95%
    interval. The interval represents combined uncertainty in
    structural class, hazard and fragility parameters, not
    measurement error.
overall_provenance : Provenance
    Combined tag of all inputs.
seed : int
    Random seed used.
```

### `compute_building_risk`

```python
def compute_building_risk(building: 'Building', typology: 'TypologyResult', hazard_curve: 'HazardCurve', fragility: 'FragilityRegistry', n_samples: 'int' = 200, seed: 'int' = 0) -> 'BuildingRisk'
```

```text
Compute annual probability of each damage state via Monte Carlo.

Parameters
----------
building : koinon_schema.Building
    Building being assessed (only its id is used here).
typology : TypologyResult
    Class probabilities (dimensionless).
hazard_curve : HazardCurve
    Annual exceedance rates (1/yr) at IM levels (g).
fragility : FragilityRegistry
    Curves per class and damage state.
n_samples : int, optional
    Number of Monte Carlo draws.
seed : int, optional
    Random seed; recorded in the result.

Returns
-------
BuildingRisk
    Annual probabilities (1/year) per damage state with samples, a
    5%-95% interval and standard deviation. The provenance of each
    quantity combines typology, hazard and fragility tags, so it is
    `SYNTHETIC` or `ILLUSTRATIVE` whenever any input is. The
    interval represents epistemic uncertainty from class, hazard and
    fragility parameters; it is not a confidence interval on
    observed damage. This is a screening quantity for prioritising
    inspection, not a statement about any building's condition.
```

### `integrate_annual_rate`

```python
def integrate_annual_rate(im_values: 'np.ndarray', rates: 'np.ndarray', curve: 'FragilityCurve', median: 'float', beta: 'float', n_grid: 'int' = 512) -> 'float'
```

```text
Integrate hazard exceedance rate with lognormal fragility over IM.

Parameters
----------
im_values : numpy.ndarray
    Strictly increasing IM levels, in g (or the curve's IM unit).
rates : numpy.ndarray
    Annual exceedance rates (1/yr) at ``im_values``.
curve : FragilityCurve
    Curve whose ``evaluate`` supplies the damage probability.
median : float
    Fragility median in IM units for this draw.
beta : float
    Fragility lognormal standard deviation (dimensionless) for this
    draw.
n_grid : int, optional
    Number of log-spaced integration points.

Returns
-------
float
    Annual rate (1/yr) of reaching the damage state for one
    hazard sample and one parameter draw. It inherits the tags of the
    hazard and fragility inputs. It is a single draw with no
    uncertainty of its own; the caller's sampling provides it.
```

## `school_screen.rank`

Portfolio ranking with top-k probabilities and rank intervals.

### `BuildingRank`

```python
class BuildingRank(building_id: 'str', top_k_prob: 'Quantity', rank_interval: 'tuple[int, int]', median_rank: 'float', provenance: 'Provenance') -> None
```

```text
Ranking summary with uncertainty for one building (never a single bare score).

Attributes
----------
building_id : str
    Identifier of the building.
top_k_prob : Quantity
    Probability (dimensionless) of ranking in the top k, with a
    normal-approximation 90% interval from the Monte Carlo sample
    count.
rank_interval : tuple of int
    5th and 95th percentile rank positions (1 = highest risk).
median_rank : float
    Median rank position.
provenance : Provenance
    Tag inherited from the risk inputs.
```

### `rank_buildings`

```python
def rank_buildings(risks: 'list[BuildingRisk]', damage_state: 'str', k: 'int' = 3, seed: 'int' = 0) -> 'list[BuildingRank]'
```

```text
Compute top-k probability and 5%-95% rank interval for each building.

Parameters
----------
risks : list of BuildingRisk
    Per-building risks with samples (annual probability, 1/year).
damage_state : str
    Damage state whose risk is ranked.
k : int, optional
    Size of the top group; clipped to the number of buildings.
seed : int, optional
    Seed for random tie-breaking.

Returns
-------
list of BuildingRank
    Sorted by descending top-k probability. Probabilities are
    dimensionless; ranks are positions. The tag is inherited from the
    damage risk. Intervals represent propagated epistemic uncertainty
    across the Monte Carlo samples (rank) and sampling error of the
    sample count (probability), not variability between sites.
    Empty input gives an empty list.
```

## `school_screen.voi`

Value-of-information (VOI) analysis for prioritizing field data collection.

### `MeasureNextItem`

```python
class MeasureNextItem(building_id: 'str', field: 'str', expected_impact: 'Quantity', provenance: 'Provenance') -> None
```

```text
One missing field prioritized by expected ranking impact.

Attributes
----------
building_id : str
    Identifier of the building with the missing field.
field : str
    Name of the missing field.
expected_impact : Quantity
    Expected ranking impact, unit "rank_impact" (dimensionless). The
    standard deviation and interval represent the spread across
    hypothetical values of the field.
provenance : Provenance
    Combined tag of the inputs behind the estimate.
```

### `compute_voi`

```python
def compute_voi(buildings: 'list[Building]', baseline_risks: 'list[BuildingRisk]', hazard_source: 'HazardSource', fragility: 'FragilityRegistry', damage_state: 'str', k: 'int' = 3, n_samples: 'int' = 100, seed: 'int' = 0, sources_dir: 'Path | None' = None) -> 'list[MeasureNextItem]'
```

```text
Estimate expected ranking impact of measuring each missing building field.

Parameters
----------
buildings : list of koinon_schema.Building
    Buildings in the portfolio.
baseline_risks : list of BuildingRisk
    Current risks (annual probability, 1/year), one per building.
hazard_source : HazardSource
    Source of hazard curves (rates 1/yr, IM in g).
fragility : FragilityRegistry
    Fragility curves.
damage_state : str
    Damage state whose ranking is examined.
k : int, optional
    Top-k size.
n_samples : int, optional
    Monte Carlo draws per hypothetical risk.
seed : int, optional
    Random seed.
sources_dir : pathlib.Path, optional
    Folder that may hold typology rules.

Returns
-------
list of MeasureNextItem
    Sorted by descending expected impact. Impacts are dimensionless
    ("rank_impact") with a combined provenance tag. The interval
    represents spread over hypothetical field values, not
    measurement error. Fields that do not affect the model get zero
    impact. Empty input gives an empty list.
```

## `school_screen.report`

Static HTML and Assessment JSON report generation.

### `build_assessments`

```python
def build_assessments(risks: 'list[BuildingRisk]', ranks: 'list[BuildingRank]', missing_fields: 'dict[str, list[str]]', method_version: 'str' = '0.1.0', timestamp: 'datetime | None' = None) -> 'list[Assessment]'
```

```text
Convert building risks and ranks into validated koinon-schema Assessment records.

Parameters
----------
risks : list of BuildingRisk
    Annual damage probabilities (1/year) with samples and intervals.
ranks : list of BuildingRank
    Rank summaries; must include every building in ``risks``.
missing_fields : dict
    Building id to the list of absent inventory fields.
method_version : str, optional
    Version string recorded on each assessment.
timestamp : datetime.datetime, optional
    Time recorded on each assessment; the current UTC time if omitted.

Returns
-------
list of koinon_schema.Assessment
    One per building. Result quantities keep their own units and
    tags (1/year, probability, rank); the interval on each is
    propagated epistemic uncertainty. Input tags record the combined
    risk-model provenance and `MEASURED` or `ASSUMED` inventory
    completeness. The seed is recorded.
```

### `write_reports`

```python
def write_reports(out_dir: 'Path', risks: 'list[BuildingRisk]', ranks: 'list[BuildingRank]', voi_items: 'list[MeasureNextItem]', missing_fields: 'dict[str, list[str]]', warnings: 'list[str]', timestamp: 'datetime | None' = None) -> 'list[Assessment]'
```

```text
Write index.html, per-building HTML pages, assessments.json, and measure_next.json.

Parameters
----------
out_dir : pathlib.Path
    Output directory; created if absent.
risks : list of BuildingRisk
    Annual damage probabilities (1/year).
ranks : list of BuildingRank
    Rank summaries (positions, dimensionless probabilities).
voi_items : list of MeasureNextItem
    Rank-impact scores (dimensionless) for missing fields.
missing_fields : dict
    Building id to absent inventory fields.
warnings : list of str
    Ingest warnings to print in the report.
timestamp : datetime.datetime, optional
    Time recorded on assessments.

Returns
-------
list of koinon_schema.Assessment
    The assessments written to ``assessments.json``. Every page and
    file carries provenance tags; the pages print the provenance
    banner when the combined tag is `SYNTHETIC` or `ILLUSTRATIVE`.
    Intervals are propagated epistemic uncertainty.
```

## `school_screen.cli`

CLI for school-screen.

### `main`

```python
def main(argv: 'list[str] | None' = None) -> 'int'
```

```text
Parse command-line arguments and run the requested command.

Parameters
----------
argv : list of str, optional
    Arguments; ``sys.argv`` is used when omitted.

Returns
-------
int
    Process exit code (0 on success, 1 for an unknown command). No
    quantity is returned; reports written by ``run`` carry the
    provenance and uncertainty described in `run_screening`.
```

### `run_screening`

```python
def run_screening(inventory_path: 'Path', hazard_path: 'Path | None', out_dir: 'Path', fragility_path: 'Path | None' = None, top_k: 'int' = 2, n_samples: 'int' = 200, seed: 'int' = 42) -> 'int'
```

```text
Execute the full offline screening pipeline.

Parameters
----------
inventory_path : pathlib.Path
    CSV or GeoJSON inventory (coordinates in degrees, area in m2).
hazard_path : pathlib.Path or None
    Hazard CSV or JSON (rates 1/yr, IM in g); None selects the
    `SYNTHETIC` generator.
out_dir : pathlib.Path
    Output directory for reports.
fragility_path : pathlib.Path, optional
    Fragility JSON; defaults to the `ILLUSTRATIVE` example file.
top_k : int, optional
    Top-k cutoff for ranking.
n_samples : int, optional
    Monte Carlo draws per building.
seed : int, optional
    Base random seed.

Returns
-------
int
    Process exit code, 0 on success. Reports written to ``out_dir``
    carry the combined provenance tag; the uncertainty in them is
    propagated epistemic uncertainty (class, hazard, fragility).
```

## `school_screen.eqhazard_adapter`

Optional methods adapter for eqhazard.

### `get_eqhazard_curve`

```python
def get_eqhazard_curve(building: 'Building', seed: 'int | None' = None) -> 'HazardCurve'
```

```text
Adapter stub for eqhazard (not installed at build time).

Parameters
----------
building : koinon_schema.Building
    Building whose site the curve would describe.
seed : int, optional
    Random seed for sampling.

Returns
-------
HazardCurve
    Never returned. A future implementation would give rates in
    1/yr at IM in g, with samples representing epistemic
    uncertainty and a provenance tag set from the source.

Raises
------
NotImplementedError
    Always.
```
