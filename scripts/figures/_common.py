"""Shared helpers for the documentation figures.

Everything here runs the package's own code on a SYNTHETIC district:
invented buildings, a synthetic hazard source and ILLUSTRATIVE fragility
curves. Nothing here is measured data and nothing here states that any
building is safe or unsafe; the figures only show how a screening rank
and its uncertainty behave.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from koinon_schema import Building, Location, Provenance, Quantity  # noqa: E402

from school_screen.fragility import FragilityRegistry  # noqa: E402
from school_screen.hazard import HazardCurve, SyntheticHazardSource  # noqa: E402
from school_screen.risk import BuildingRisk, compute_building_risk  # noqa: E402
from school_screen.typology import ILLUSTRATIVE_CLASSES, infer_typology  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
IMG = ROOT / "docs" / "_static" / "img"
FRAGILITY = ROOT / "examples" / "fragility_illustrative.json"
DS = "DS2_EXTENSIVE"
N_BUILDINGS = 16
N_SAMPLES = 150
TOP_K = 4
STAMP = (
    "SYNTHETIC district, ILLUSTRATIVE fragility. "
    "Prioritises inspection; states nothing about safety."
)

BLUE = "#2b6cb0"
ORANGE = "#dd6b20"
GREY = "#718096"
DARK = "#1a202c"

plt.rcParams.update(
    {
        "figure.dpi": 110,
        "savefig.dpi": 110,
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": GREY,
        "axes.labelcolor": DARK,
        "text.color": DARK,
        "xtick.color": DARK,
        "ytick.color": DARK,
    }
)


class DistrictHazard:
    """Synthetic hazard whose level decays with distance from a synthetic source.

    Wraps `SyntheticHazardSource` and scales its rates by a factor that
    depends on the building location. The factor has no physical basis.
    """

    def __init__(self, scale: float = 1.0, n_samples: int = 24) -> None:
        self.base = SyntheticHazardSource(n_samples=n_samples)
        self.scale = scale

    def get_hazard_curve(self, building: Building, seed: int | None = None) -> HazardCurve:
        curve = self.base.get_hazard_curve(building, seed=seed)
        loc = building.location
        assert loc is not None
        d = np.hypot(loc.latitude - 10.03, loc.longitude - 20.04) / 0.05
        factor = self.scale * (0.55 + 1.3 * np.exp(-d))
        rows = (np.asarray(curve.rate_samples) * factor).tolist()
        return dataclasses.replace(curve, rate_samples=rows)


def make_district(seed: int = 7) -> tuple[list[Building], dict[str, str]]:
    """Return invented buildings (no class known) and the hidden true class of each."""
    rng = np.random.default_rng(seed)
    buildings: list[Building] = []
    truth: dict[str, str] = {}
    for i in range(N_BUILDINGS):
        bid = f"SYN-{i + 1:02d}"
        lat = 10.0 + rng.uniform(0.0, 0.08)
        lon = 20.0 + rng.uniform(0.0, 0.08)
        year = int(rng.integers(1950, 2015)) if rng.random() > 0.3 else None
        storeys = int(rng.integers(1, 5)) if rng.random() > 0.3 else None
        area = float(rng.uniform(900, 4200))
        occ = float(rng.integers(150, 900))
        truth[bid] = str(rng.choice(ILLUSTRATIVE_CLASSES, p=[0.4, 0.3, 0.3]))
        buildings.append(
            Building(
                id=bid,
                location=Location(
                    latitude=lat, longitude=lon, precision_m=50.0, provenance=Provenance.SYNTHETIC
                ),
                year_built=year,
                storeys=storeys,
                floor_area=Quantity(value=area, unit="m2", provenance=Provenance.SYNTHETIC),
                occupancy_count=Quantity(
                    value=occ, unit="persons", provenance=Provenance.SYNTHETIC
                ),
            )
        )
    return buildings, truth


def reveal(b: Building, cls: str) -> Building:
    """Return a copy of ``b`` with its structural class 'measured' (synthetically)."""
    data = b.model_dump()
    data["structural_class"] = {cls: 1.0}
    data["field_provenance"] = {"structural_class": Provenance.SYNTHETIC.value}
    return Building.model_validate(data)


def fragility(median_scale: float = 1.0, beta_scale: float = 1.0) -> FragilityRegistry:
    """Load the illustrative registry, optionally scaling medians and betas."""
    reg = FragilityRegistry.from_json(FRAGILITY)
    curves = {
        k: dataclasses.replace(c, median=c.median * median_scale, beta=c.beta * beta_scale)
        for k, c in reg.curves.items()
    }
    return FragilityRegistry(curves=curves, provenance=reg.provenance)


def compute_risks(
    buildings: list[Building],
    hazard: DistrictHazard,
    frag: FragilityRegistry,
    n_samples: int = N_SAMPLES,
    seed: int = 100,
) -> list[BuildingRisk]:
    """Run the package's own Monte Carlo risk for every building."""
    out = []
    for idx, b in enumerate(buildings):
        out.append(
            compute_building_risk(
                b,
                infer_typology(b),
                hazard.get_hazard_curve(b, seed=seed + idx),
                frag,
                n_samples=n_samples,
                seed=seed + idx,
            )
        )
    return out


def rank_matrix(risks: list[BuildingRisk], seed: int = 0) -> np.ndarray:
    """Rank of each building in each Monte Carlo draw (1 = highest risk), shape (n, draws)."""
    m = np.asarray([r.damage_risks[DS].samples for r in risks], dtype=float)
    rng = np.random.default_rng(seed)
    tie = rng.uniform(size=m.shape)
    ranks = np.empty(m.shape, dtype=int)
    for s in range(m.shape[1]):
        order = np.lexsort((-tie[:, s], -m[:, s]))
        ranks[order, s] = np.arange(1, m.shape[0] + 1)
    return ranks


def stamp(fig: plt.Figure, text: str = STAMP) -> None:
    """Label a figure as synthetic or illustrative."""
    fig.text(0.01, 0.005, text, fontsize=7.5, color=GREY, ha="left", va="bottom")


def save(fig: plt.Figure, name: str, stamp_text: str = STAMP) -> Path:
    """Save a figure under docs/_static/img."""
    IMG.mkdir(parents=True, exist_ok=True)
    path = IMG / name
    stamp(fig, stamp_text)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
