"""Figure: Monte Carlo convergence of one bundled-example building's risk."""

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
from school_screen.risk import compute_building_risk  # noqa: E402
from school_screen.typology import infer_typology  # noqa: E402

BUNDLED = (
    "Bundled example files: invented ASSUMED hazard, ILLUSTRATIVE fragility. "
    "Prioritises inspection; states nothing about safety."
)
N_LIST = [10, 25, 50, 100, 200, 400]
SEEDS = range(8)


def main() -> None:
    ing = load_inventory(ROOT / "examples" / "inventory.csv")
    reg = FragilityRegistry.from_json(FRAGILITY)
    haz = FileHazardSource(ROOT / "examples" / "hazard.csv")
    ds = reg.damage_states[-1]
    out = {}
    for b in (ing.buildings[0], ing.buildings[2]):
        ty = infer_typology(b)
        hc = haz.get_hazard_curve(b, seed=0)
        means = np.empty((len(N_LIST), len(SEEDS)))
        widths = np.empty_like(means)
        for i, n in enumerate(N_LIST):
            for j, s in enumerate(SEEDS):
                q = compute_building_risk(b, ty, hc, reg, n_samples=n, seed=s).damage_risks[ds]
                means[i, j] = q.value
                widths[i, j] = (q.interval[1] - q.interval[0]) / q.value
        out[b.id] = (means, widths)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for (bid, (means, widths)), col in zip(out.items(), [BLUE, ORANGE]):
        for j in range(means.shape[1]):
            axes[0].plot(N_LIST, means[:, j], color=col, alpha=0.25, lw=1)
        axes[0].plot(N_LIST, means.mean(1), "o-", color=col, label=f"{bid} (mean over seeds)")
        axes[1].plot(N_LIST, widths.mean(1), "o-", color=col, label=bid)
    axes[0].set_xscale("log")
    axes[0].set_xlabel("Monte Carlo draws per building")
    axes[0].set_ylabel(f"mean annual probability of {ds} (1/year)")
    axes[0].set_title("Seed-to-seed scatter shrinks with draws", loc="left", fontsize=10)
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].set_xscale("log")
    axes[1].set_xlabel("Monte Carlo draws per building")
    axes[1].set_ylabel("5-95% interval width / mean")
    axes[1].set_title("Relative interval width settles; it is not noise", loc="left", fontsize=10)
    axes[1].legend(frameon=False, fontsize=8)
    for a in axes:
        a.grid(alpha=0.2, color=DARK)
        a.axhline(0, color=GREY, lw=0)
    fig.tight_layout()
    print("wrote", save(fig, "convergence.png", BUNDLED))


if __name__ == "__main__":
    main()
