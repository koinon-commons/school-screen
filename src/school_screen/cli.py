"""CLI for school-screen.

Runs the offline screening pipeline and writes reports. Units and
provenance are those of the underlying modules: risks are annual
probabilities (1/year) with Monte Carlo intervals, and every report
inherits the combined provenance tag of its inputs, with a visible
banner when any input is `SYNTHETIC` or `ILLUSTRATIVE`. The seed is
recorded in the output.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from school_screen.fragility import FragilityRegistry
from school_screen.hazard import FileHazardSource, HazardSource, SyntheticHazardSource
from school_screen.ingest import load_inventory
from school_screen.rank import rank_buildings
from school_screen.report import write_reports
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology
from school_screen.voi import compute_voi

DEFAULT_FRAGILITY = (
    Path(__file__).resolve().parent.parent.parent / "examples" / "fragility_illustrative.json"
)


def run_screening(
    inventory_path: Path,
    hazard_path: Path | None,
    out_dir: Path,
    fragility_path: Path | None = None,
    top_k: int = 2,
    n_samples: int = 200,
    seed: int = 42,
) -> int:
    """Execute the full offline screening pipeline.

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
    """
    ing = load_inventory(inventory_path)
    frag_file = fragility_path or DEFAULT_FRAGILITY
    fragility = FragilityRegistry.from_json(frag_file)

    haz_source: HazardSource = (
        FileHazardSource(hazard_path)
        if hazard_path is not None
        else SyntheticHazardSource(n_samples=32)
    )

    risks = []
    for idx, b in enumerate(ing.buildings):
        typ = infer_typology(b)
        haz = haz_source.get_hazard_curve(b, seed=seed + idx)
        risks.append(
            compute_building_risk(
                b,
                typ,
                haz,
                fragility,
                n_samples=n_samples,
                seed=seed + idx,
            )
        )

    target_ds = fragility.damage_states[-1]
    ranks = rank_buildings(risks, damage_state=target_ds, k=top_k, seed=seed)
    voi_items = compute_voi(
        ing.buildings,
        risks,
        haz_source,
        fragility,
        damage_state=target_ds,
        k=top_k,
        n_samples=max(40, n_samples // 2),
        seed=seed,
    )
    write_reports(
        out_dir=out_dir,
        risks=risks,
        ranks=ranks,
        voi_items=voi_items,
        missing_fields=ing.missing_fields,
        warnings=ing.warnings,
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Parse command-line arguments and run the requested command.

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
    """
    parser = argparse.ArgumentParser(prog="school-screen", description="Seismic school screening.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Run screening on an inventory.")
    p_run.add_argument("inventory", type=Path, help="Path to CSV or GeoJSON inventory.")
    p_run.add_argument("--hazard", type=Path, default=None, help="Path to hazard CSV or JSON.")
    p_run.add_argument("--fragility", type=Path, default=None, help="Path to fragility JSON.")
    p_run.add_argument("--out", type=Path, required=True, help="Output directory.")
    p_run.add_argument("--top-k", type=int, default=2, help="Top-k cutoff for ranking.")
    p_run.add_argument("--samples", type=int, default=200, help="Monte Carlo sample count.")
    p_run.add_argument("--seed", type=int, default=42, help="Random seed.")

    args = parser.parse_args(argv)
    if args.command == "run":
        return run_screening(
            inventory_path=args.inventory,
            hazard_path=args.hazard,
            out_dir=args.out,
            fragility_path=args.fragility,
            top_k=args.top_k,
            n_samples=args.samples,
            seed=args.seed,
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
