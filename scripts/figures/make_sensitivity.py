"""Figure: sensitivity of the ranking to model inputs and the measure-next list."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from _common import (  # noqa: E402
    BLUE,
    DS,
    GREY,
    ORANGE,
    TOP_K,
    DistrictHazard,
    compute_risks,
    fragility,
    make_district,
    rank_matrix,
    save,
)

from school_screen.voi import compute_voi  # noqa: E402

N = 80

SCENARIOS = [
    ("hazard rates x0.5", dict(h=0.5)),
    ("hazard rates x2", dict(h=2.0)),
    ("fragility medians x0.8", dict(m=0.8)),
    ("fragility medians x1.25", dict(m=1.25)),
    ("fragility beta x0.7", dict(b=0.7)),
    ("fragility beta x1.4", dict(b=1.4)),
]


def median_ranks(buildings, h=1.0, m=1.0, b=1.0):
    risks = compute_risks(buildings, DistrictHazard(scale=h), fragility(m, b), n_samples=N)
    rm = rank_matrix(risks)
    return np.median(rm, axis=1), rm


def main() -> None:
    buildings, _ = make_district()
    base, base_rm = median_ranks(buildings)
    base_top = set(np.argsort(base)[:TOP_K])
    shifts, swaps = [], []
    for _, kw in SCENARIOS:
        med, _ = median_ranks(buildings, **kw)
        shifts.append(float(np.mean(np.abs(med - base))))
        swaps.append(TOP_K - len(base_top & set(np.argsort(med)[:TOP_K])))
        print(kw, shifts[-1], swaps[-1])

    risks = compute_risks(buildings, DistrictHazard(), fragility(), n_samples=N)
    voi = compute_voi(
        buildings, risks, DistrictHazard(), fragility(), damage_state=DS, k=TOP_K, n_samples=40
    )
    agg: dict[str, list[float]] = {}
    for it in voi:
        agg.setdefault(it.field, []).append(it.expected_impact.value)
    fields = sorted(agg, key=lambda f: -np.mean(agg[f]))

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(11, 4.6))
    y = range(len(SCENARIOS))
    ax.barh(y, shifts, color=[BLUE if s == 0 else ORANGE for s in swaps], alpha=0.85)
    for i, s in enumerate(swaps):
        ax.text(
            shifts[i] + 0.02, i, f"{s} of {TOP_K} top-set members change", va="center", fontsize=8
        )
    ax.set_yticks(list(y))
    ax.set_yticklabels([s for s, _ in SCENARIOS])
    ax.invert_yaxis()
    ax.set_xlabel("mean absolute change in median rank (positions)")
    ax.set_xlim(0, max(shifts) * 1.8 + 0.05)
    ax.set_title("Sensitivity to model inputs", loc="left", fontsize=11)
    ax2.barh(range(len(fields)), [float(np.mean(agg[f])) for f in fields], color=GREY, alpha=0.85)
    ax2.set_yticks(range(len(fields)))
    ax2.set_yticklabels(fields)
    ax2.invert_yaxis()
    ax2.set_xlabel("mean expected rank impact (dimensionless)")
    ax2.set_title("Measure next: missing fields by impact", loc="left", fontsize=11)
    fig.tight_layout()
    save(fig, "sensitivity.png")
    print("ok", fields, {f: round(float(np.mean(v)), 3) for f, v in agg.items()})


if __name__ == "__main__":
    main()
