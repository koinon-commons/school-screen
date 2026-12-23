"""Execute the tutorial cells in a real Jupyter kernel and write docs/tutorial.ipynb.

Run from the repository root: ``uv run python scripts/make_tutorial.py``. Each code cell
is executed in order in one kernel (nbclient) with the bundled (ILLUSTRATIVE) example
files, so the stored outputs are real and nothing is typed by hand. Needs the ``docs``
dependency group: ``uv sync --group docs``.
"""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "tutorial.ipynb"

CELLS: list[tuple[str, str]] = [
    (
        "# Tutorial: from an inventory to a ranked list\n\n"
        "This page walks through the pipeline one stage at a time on the bundled example "
        "files (`examples/inventory.csv`, `examples/hazard.csv`, "
        "`examples/fragility_illustrative.json`). Every code block is executed in order by "
        "`scripts/make_tutorial.py`, which pastes the real output under it, and by the "
        "test suite. All numbers are `ILLUSTRATIVE`: they show how the package behaves, "
        "not how any real building behaves.\n\n"
        "## 1. Load the inventory\n\n"
        "`load_inventory` parses the CSV into `koinon_schema.Building` records. Blank "
        "cells stay missing; they are never filled with a guess.",
        "from pathlib import Path\n\n"
        "from school_screen.ingest import load_inventory\n\n"
        'ing = load_inventory(Path("examples/inventory.csv"))\n'
        "for b in ing.buildings:\n"
        "    print(b.id, b.year_built, b.storeys, b.structural_class)\n"
        'print("warnings:", ing.warnings)',
    ),
    (
        "## 2. Infer the structural class\n\n"
        "A stated class is used as given. When the class is unknown, the result is a "
        "probability distribution over the three illustrative classes, so the "
        "uncertainty carries forward instead of being hidden.",
        "from school_screen.typology import infer_typology\n\n"
        "for b in ing.buildings[:3]:\n"
        "    t = infer_typology(b)\n"
        "    probs = {k: round(v, 2) for k, v in t.probabilities.items()}\n"
        "    print(b.id, probs, t.provenance.value)",
    ),
    (
        "## 3. Read the hazard curve and the fragility curves\n\n"
        "The hazard file gives annual exceedance rates (1/year) at intensity levels (g); "
        "its three rate columns become three epistemic samples. See the "
        "[gallery](gallery.md) for a plot of both.",
        "from school_screen.fragility import FragilityRegistry\n"
        "from school_screen.hazard import FileHazardSource\n\n"
        'haz = FileHazardSource(Path("examples/hazard.csv"))\n'
        'frag = FragilityRegistry.from_json(Path("examples/fragility_illustrative.json"))\n'
        "curve = haz.get_hazard_curve(ing.buildings[0], seed=0)\n"
        'print("IM levels (g):", curve.im_values)\n'
        'print("hazard sample rows:", len(curve.rate_samples))\n'
        'print("damage states:", frag.damage_states)\n'
        'print("provenance:", curve.provenance.value, frag.provenance.value)',
    ),
    (
        "## 4. Compute risk by Monte Carlo\n\n"
        "`compute_building_risk` draws a class, a hazard row and fragility parameters, "
        "integrates the annual rate, and reports the mean with a 5-95% interval. The "
        "seed is an input, so the run is reproducible.",
        "from school_screen.risk import compute_building_risk\n\n"
        "ds = frag.damage_states[-1]\n"
        "risks = []\n"
        "for i, b in enumerate(ing.buildings):\n"
        "    r = compute_building_risk(\n"
        "        b, infer_typology(b), haz.get_hazard_curve(b, seed=i), frag, n_samples=100, seed=i\n"
        "    )\n"
        "    risks.append(r)\n"
        "    q = r.damage_risks[ds]\n"
        '    print(f"{b.id}: {q.value:.2e} {q.unit}, 90% [{q.interval[0]:.1e}, {q.interval[1]:.1e}]")',
    ),
    (
        "## 5. Rank with uncertainty\n\n"
        "Buildings are ordered in every joint draw. The result is a rank interval and the "
        "probability of being in the top k, never a bare position.",
        "from school_screen.rank import rank_buildings\n\n"
        "for r in rank_buildings(risks, ds, k=2):\n"
        "    print(\n"
        '        f"{r.building_id}: rank {r.rank_interval[0]}-{r.rank_interval[1]}, "\n'
        '        f"top-2 probability {r.top_k_prob.value:.2f}"\n'
        "    )",
    ),
    (
        "## 6. Decide what to measure next\n\n"
        "`compute_voi` substitutes hypothetical values for each missing field and measures "
        "how much the ranking would move. A large expected impact means measuring that "
        "field would resolve the most ordering.",
        "from school_screen.voi import compute_voi\n\n"
        "items = compute_voi(\n"
        "    ing.buildings, risks, haz, frag, ds, k=2, n_samples=40, seed=0\n"
        ")\n"
        "for it in items[:5]:\n"
        '    print(it.building_id, it.field, f"{it.expected_impact.value:.2f}")',
    ),
    (
        "## 7. Write the reports\n\n"
        "The CLI does all of the above and writes static HTML plus validated "
        "`Assessment` JSON. Every page carries the ILLUSTRATIVE banner.",
        "import json\nimport tempfile\n\n"
        "from school_screen.cli import main\n\n"
        "with tempfile.TemporaryDirectory() as d:\n"
        '    code = main(["run", "examples/inventory.csv", "--hazard", "examples/hazard.csv",\n'
        '                 "--out", d, "--samples", "40"])\n'
        '    files = sorted(str(p.relative_to(d)).replace("\\\\", "/") for p in Path(d).rglob("*") if p.is_file())\n'
        '    print("exit code:", code)\n'
        "    print(files)\n"
        '    first = json.loads((Path(d) / "assessments.json").read_text(encoding="utf-8"))[0]\n'
        '    print("assessment keys:", sorted(first)[:6])',
    ),
]


def _format(code: str) -> str:
    """Format a cell with ruff so the page matches `ruff format --check` on the docs."""
    proc = subprocess.run(
        [sys.executable, "-m", "ruff", "format", "--stdin-filename", "cell.py", "-"],
        input=code,
        capture_output=True,
        text=True,
        check=True,
        cwd=ROOT,
    )
    return proc.stdout.rstrip().replace("\r\n", "\n")


def cell_sources() -> list[tuple[str, str]]:
    """The (markdown, formatted code) pairs, in order."""
    return [(md, _format(raw)) for md, raw in CELLS]


def run_in_process() -> list[str]:
    """Run the code cells in one namespace and return each cell's stdout.

    Used by the test suite to check the stored notebook outputs without a kernel.
    """
    os.chdir(ROOT)
    ns: dict = {"__name__": "__tutorial__"}
    outs: list[str] = []
    for _, code in cell_sources():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            exec(compile(code, "tutorial", "exec"), ns)
        outs.append(buf.getvalue())
    return outs


def build():
    """Build the notebook and execute it in a kernel with the repository root as cwd."""
    import nbformat
    from nbclient import NotebookClient

    nb = nbformat.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    for md, code in cell_sources():
        nb.cells.append(nbformat.v4.new_markdown_cell(md))
        nb.cells.append(nbformat.v4.new_code_cell(code))
    NotebookClient(
        nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}
    ).execute()
    for i, cell in enumerate(nb.cells):
        cell["id"] = f"cell-{i:02d}"
        if cell.cell_type == "code":
            cell.execution_count = None
            for o in cell.outputs:
                o.pop("execution_count", None)
    nbformat.validate(nb)
    return nb


if __name__ == "__main__":
    import nbformat

    nbformat.write(build(), OUT)
    print("wrote", OUT)
