"""Figures: ranked buildings with intervals, rank-probability heatmap, synthetic district map."""

from __future__ import annotations

import sys

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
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

from school_screen.rank import rank_buildings  # noqa: E402


def main() -> None:
    buildings, _ = make_district()
    risks = compute_risks(buildings, DistrictHazard(), fragility())
    ranks = rank_buildings(risks, DS, k=TOP_K)
    by_id = {r.building_id: r for r in risks}
    rm = rank_matrix(risks)
    idx = {r.building_id: i for i, r in enumerate(risks)}

    # 1. ranked buildings with 5-95% intervals on annual probability
    order = [r.building_id for r in ranks]
    fig, (ax, ax2) = plt.subplots(
        1, 2, figsize=(10, 6), gridspec_kw={"width_ratios": [3, 2]}, sharey=True
    )
    for y, bid in enumerate(order):
        q = by_id[bid].damage_risks[DS]
        lo, hi = q.interval
        top = next(r for r in ranks if r.building_id == bid).top_k_prob.value
        ax.plot([lo, hi], [y, y], color=BLUE, lw=3, alpha=0.5, solid_capstyle="round")
        ax.plot(q.value, y, "o", color=ORANGE if top >= 0.5 else BLUE, ms=6)
        r = next(r for r in ranks if r.building_id == bid)
        ax2.plot(r.rank_interval, [y, y], color=BLUE, lw=3, alpha=0.5, solid_capstyle="round")
        ax2.plot(r.median_rank, y, "o", color=ORANGE if top >= 0.5 else BLUE, ms=6)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels(order)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlabel(f"annual probability of {DS} (1/year), mean and 5-95% interval")
    ax.set_title("Ranked by top-%d probability" % TOP_K, loc="left", fontsize=11)
    ax2.set_xlabel("rank position (1 = highest risk), 5-95%")
    ax2.set_xlim(0.5, len(order) + 0.5)
    ax2.set_title("Rank interval", loc="left", fontsize=11)
    fig.suptitle(
        "Screening rank with uncertainty (orange: top-%d probability at least 0.5)" % TOP_K,
        x=0.01,
        ha="left",
        fontsize=12,
    )
    fig.tight_layout()
    save(fig, "ranked_uncertainty.png")

    # 2. rank-probability heatmap
    n = len(order)
    mat = np.zeros((n, n))
    for row, bid in enumerate(order):
        counts = np.bincount(rm[idx[bid]], minlength=n + 1)[1:]
        mat[row] = counts / counts.sum()
    fig, ax = plt.subplots(figsize=(8, 6.2))
    im = ax.imshow(mat, cmap="Blues", aspect="auto", vmin=0, vmax=max(0.6, mat.max()))
    ax.set_xticks(range(n))
    ax.set_xticklabels(range(1, n + 1))
    ax.set_yticks(range(n))
    ax.set_yticklabels(order)
    ax.set_xlabel("rank position (1 = highest risk)")
    ax.axvline(TOP_K - 0.5, color=ORANGE, lw=1.5, ls="--")
    ax.text(TOP_K - 0.4, -0.9, f"top-{TOP_K} cut", color=ORANGE, fontsize=8)
    fig.colorbar(im, ax=ax, label="probability of holding that rank")
    ax.set_title("Rank-probability matrix", loc="left", fontsize=12)
    for s in ax.spines.values():
        s.set_visible(False)
    save(fig, "rank_heatmap.png")

    # 3. map-style scatter of the synthetic district
    top = {r.building_id: r.top_k_prob.value for r in ranks}
    width = {r.building_id: r.rank_interval[1] - r.rank_interval[0] for r in ranks}
    fig, ax = plt.subplots(figsize=(7.5, 6.2))
    lon = [b.location.longitude for b in buildings]
    lat = [b.location.latitude for b in buildings]
    occ = [b.occupancy_count.value for b in buildings]
    sc = ax.scatter(
        lon,
        lat,
        s=[o / 3 for o in occ],
        c=[top[b.id] for b in buildings],
        cmap="YlOrRd",
        vmin=0,
        vmax=1,
        edgecolor=GREY,
        linewidth=0.8,
        alpha=0.9,
    )
    ax.plot(20.04, 10.03, "*", color="black", ms=14)
    ax.text(20.043, 10.033, "synthetic hazard centre", fontsize=8)
    for b in buildings:
        ax.annotate(
            f"{b.id[-2:]} (+/-{width[b.id] / 2:.0f})",
            (b.location.longitude, b.location.latitude),
            xytext=(6, 6),
            textcoords="offset points",
            fontsize=7.5,
        )
    fig.colorbar(sc, ax=ax, label=f"top-{TOP_K} probability")
    ax.set_xlabel("synthetic longitude (deg)")
    ax.set_ylabel("synthetic latitude (deg)")
    ax.set_aspect("equal")
    ax.set_title(
        "Synthetic district: colour is top-%d probability, size is occupancy count\n"
        "labels: building number (+/- half rank-interval width)" % TOP_K,
        loc="left",
        fontsize=10,
    )
    save(fig, "district_map.png")
    print("ok")


if __name__ == "__main__":
    main()
