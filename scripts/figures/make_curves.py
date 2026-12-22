"""Figures: bundled hazard curve band, illustrative fragility curves, and the risk integrand."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from _common import BLUE, DARK, FRAGILITY, GREY, ORANGE, ROOT, save  # noqa: E402

from school_screen.fragility import FragilityRegistry  # noqa: E402
from school_screen.hazard import FileHazardSource  # noqa: E402
from school_screen.ingest import load_inventory  # noqa: E402

BUNDLED = (
    "Bundled example files: invented ASSUMED hazard, ILLUSTRATIVE fragility. "
    "Prioritises inspection; states nothing about safety."
)


def main() -> None:
    ing = load_inventory(ROOT / "examples" / "inventory.csv")
    haz = FileHazardSource(ROOT / "examples" / "hazard.csv")
    curve = haz.get_hazard_curve(ing.buildings[0], seed=0)
    im = np.asarray(curve.im_values)
    rates = np.asarray(curve.rate_samples)
    reg = FragilityRegistry.from_json(FRAGILITY)
    ds = reg.damage_states[-1]
    grid = np.geomspace(im[0], im[-1], 512)

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    ax = axes[0]
    ax.fill_between(im, rates.min(0), rates.max(0), color=BLUE, alpha=0.25, label="p10 to p90 rows")
    ax.plot(im, np.median(rates, 0), "o-", color=BLUE, label="median row")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("intensity measure (g)")
    ax.set_ylabel("annual exceedance rate (1/year)")
    ax.set_title("Hazard curve, examples/hazard.csv", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)

    ax = axes[1]
    for cls, col in zip(sorted({k[0] for k in reg.curves}), [BLUE, ORANGE, GREY]):
        c = reg.get(cls, ds)
        ax.plot(grid, c.evaluate(grid), color=col, label=f"{cls} (m={c.median}, beta={c.beta})")
    ax.set_xscale("log")
    ax.set_xlabel("intensity measure (g)")
    ax.set_ylabel(f"P({ds} or worse | IM)")
    ax.set_title("ILLUSTRATIVE fragility curves", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=7.5)

    ax = axes[2]
    g = np.exp(np.interp(np.log(grid), np.log(im), np.log(np.median(rates, 0))))
    drate = -np.gradient(g, grid)
    for cls, col in zip(sorted({k[0] for k in reg.curves}), [BLUE, ORANGE, GREY]):
        integrand = reg.get(cls, ds).evaluate(grid) * drate
        ax.plot(grid, integrand * grid, color=col, label=cls)
    ax.set_xscale("log")
    ax.set_xlabel("intensity measure (g)")
    ax.set_ylabel("contribution to annual rate per ln(IM)")
    ax.set_title("Where the annual rate comes from (median row)", loc="left", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    for a in axes:
        a.grid(alpha=0.2, color=DARK)
    fig.tight_layout()
    print("wrote", save(fig, "curves.png", BUNDLED))


if __name__ == "__main__":
    main()
