# How-to guides

Short recipes. Code blocks marked `python example` are run by the test suite from the repository root.

## Run the whole pipeline from the command line

```bash
uv run school-screen run examples/inventory.csv --hazard examples/hazard.csv --out out/ \
    --samples 200 --seed 42 --top-k 2
```

Without `--hazard` the `SYNTHETIC` hazard generator is used. `--fragility FILE` replaces the bundled `ILLUSTRATIVE` curves. See [cli](cli.md).

## Write your own fragility file

The file is JSON with a provenance tag and a list of curves, one per structural class and damage state:

```json
{
  "provenance": "ASSUMED",
  "curves": [
    {"structural_class": "MY_CLASS", "damage_state": "DS1", "median": 0.3, "beta": 0.5,
     "median_log_std": 0.1, "beta_std": 0.03}
  ]
}
```

`median` is in g, `beta` is the lognormal standard deviation, and the two `*_std` fields are the epistemic standard deviations of ln(median) and of beta (zero switches that perturbation off). Tag the file with what it really is: if the numbers are not from a source you can cite, they are not `MEASURED`.

## Give a building a known structural class

In the inventory CSV, put the class label in `structural_class`. A stated class gets probability 1 and the tag recorded for the field. In Python you can pass a distribution, for example `{"A": 0.7, "B": 0.3}`, to `Building(structural_class=...)`.

## Plug in your own hazard source

Any object with `get_hazard_curve(building, seed)` returning a `HazardCurve` works.

```python example
from pathlib import Path

from koinon_schema import Provenance

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import HazardCurve
from school_screen.ingest import load_inventory
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology


class TwoRowHazard:
    """A toy source: two epistemic rows with the same shape at two levels."""

    def get_hazard_curve(self, building, seed=None):
        im = [0.05, 0.1, 0.2, 0.4, 0.8]
        base = [0.08, 0.03, 0.01, 0.0025, 0.0004]
        rows = [base, [r * 1.5 for r in base]]
        return HazardCurve(
            im_values=im, rate_samples=rows, im_unit="g", provenance=Provenance.ASSUMED
        )


ing = load_inventory(Path("examples/inventory.csv"))
frag = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))
b = ing.buildings[0]
r = compute_building_risk(
    b, infer_typology(b), TwoRowHazard().get_hazard_curve(b), frag, n_samples=50, seed=1
)
q = r.damage_risks[frag.damage_states[-1]]
print(f"{q.value:.2e} {q.unit} {r.overall_provenance.value}")
```

The result is still tagged `ILLUSTRATIVE` because the fragility file is.

## Check reproducibility

The assessment records carry a timestamp (and so a different `content_hash` each run), but their `results` are identical for the same seed.

```python example
from school_screen.cli import main
import json
import tempfile
from pathlib import Path

outs = []
for _ in range(2):
    with tempfile.TemporaryDirectory() as d:
        main(["run", "examples/inventory.csv", "--out", d, "--samples", "30", "--seed", "5"])
        data = json.loads((Path(d) / "assessments.json").read_text(encoding="utf-8"))
        outs.append([a["results"] for a in data])
assert outs[0] == outs[1]
print("identical results for", len(outs[0]), "buildings")
```

## Read a report

Open `out/index.html`. The banner at the top states the weakest provenance in the run. The table lists each building with its risk interval, rank interval and top-k probability. The measure-next list gives the missing fields to measure first. Per-building pages are in `out/buildings/`. `assessments.json` holds the same results as validated `koinon_schema.Assessment` records.

## Choose the number of Monte Carlo draws

Use enough draws that the interval widths stop moving: the [convergence figure](gallery.md#monte-carlo-convergence) shows the width settling by a few hundred draws on the bundled example. The default in the CLI is 200. Increase it when ranks near the top-k cut matter.

## Regenerate the figures and the tutorial notebook

```bash
uv sync --group figures --group docs
uv run python scripts/figures/make_ranking.py
uv run python scripts/figures/make_collapse.py
uv run python scripts/figures/make_sensitivity.py
uv run python scripts/figures/make_curves.py
uv run python scripts/figures/make_convergence.py
uv run python scripts/make_tutorial.py
uv run python scripts/make_api_docs.py
```

## Build the documentation site locally

```bash
pip install mkdocs-material mkdocs-jupyter
mkdocs build --strict
```
