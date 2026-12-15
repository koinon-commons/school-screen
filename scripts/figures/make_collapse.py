"""Figures: GIF of ranking uncertainty collapsing as data are added, and the social hero image."""

from __future__ import annotations

import io
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from _common import (  # noqa: E402
    BLUE,
    DARK,
    GREY,
    IMG,
    N_SAMPLES,
    ORANGE,
    STAMP,
    DistrictHazard,
    compute_risks,
    fragility,
    make_district,
    rank_matrix,
    reveal,
)

STAGES = [0, 2, 4, 6, 8, 10, 12, 14, 16]


def draw(ax, ids, ranks, known, title):
    """Draw 5-95% rank intervals for ``ids`` in a fixed order."""
    n = len(ids)
    for y, bid in enumerate(ids):
        r = ranks[bid]
        lo, hi = np.percentile(r, [5, 95])
        col = ORANGE if bid in known else BLUE
        ax.plot([lo, hi], [y, y], color=col, lw=4, alpha=0.55, solid_capstyle="round")
        ax.plot(np.median(r), y, "o", color=col, ms=6)
    ax.set_yticks(range(n))
    ax.set_yticklabels(ids, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0.3, n + 0.7)
    ax.set_xlabel("rank position (1 = highest risk), median and 5-95%")
    ax.set_title(title, loc="left", fontsize=11)


def main() -> None:
    buildings, truth = make_district()
    hazard = DistrictHazard()
    frag = fragility()
    rng = np.random.default_rng(3)
    order = list(rng.permutation(len(buildings)))

    # incremental: recompute only the buildings whose class was just measured
    current = list(buildings)
    risks = compute_risks(current, hazard, frag)
    stage_ranks: list[dict[str, np.ndarray]] = []
    stage_known: list[set[str]] = []
    done = 0
    for st in STAGES:
        while done < st:
            i = order[done]
            current[i] = reveal(current[i], truth[current[i].id])
            risks[i] = compute_risks([current[i]], hazard, frag, seed=100 + i)[0]
            done += 1
        rm = rank_matrix(risks)
        stage_ranks.append({r.building_id: rm[k] for k, r in enumerate(risks)})
        stage_known.append({current[i].id for i in order[:st]})
        print("stage", st)

    final = stage_ranks[-1]
    ids = sorted(final, key=lambda b: np.median(final[b]))

    def mean_width(rk):
        return float(np.mean([np.subtract(*np.percentile(rk[b], [95, 5])) for b in rk]))

    widths = [mean_width(r) for r in stage_ranks]
    frames = []
    for st, rk, kn, w in zip(STAGES, stage_ranks, stage_known, widths):
        fig, (ax, ax2) = plt.subplots(1, 2, figsize=(10, 6), gridspec_kw={"width_ratios": [3, 1.6]})
        draw(
            ax,
            ids,
            rk,
            kn,
            f"Structural class measured for {st} of {len(ids)} buildings (orange)",
        )
        ax2.plot(STAGES, widths, color=GREY, lw=1.5)
        ax2.plot(st, w, "o", color=ORANGE, ms=9)
        ax2.set_xlabel("buildings with measured class")
        ax2.set_ylabel("mean 5-95% rank interval width")
        ax2.set_ylim(0, max(widths) * 1.1)
        ax2.set_title("Uncertainty vs data", loc="left", fontsize=11)
        fig.text(0.01, 0.005, STAMP, fontsize=7.5, color=GREY)
        fig.tight_layout(rect=(0, 0.03, 1, 1))
        buf = io.BytesIO()
        fig.savefig(buf, format="png", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        frames.append(Image.open(buf).convert("P", palette=Image.ADAPTIVE))
    durations = [1100] * (len(frames) - 1) + [2800]
    frames[0].save(
        IMG / "uncertainty_collapse.gif",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )

    # hero / social preview 1280x640: before vs after
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 6.4), dpi=100)
    draw(axes[0], ids, stage_ranks[0], stage_known[0], "Before: no classes measured")
    draw(axes[1], ids, stage_ranks[-1], stage_known[-1], "After: all classes measured")
    axes[1].set_ylabel("")
    fig.suptitle(
        "school-screen: rank school buildings by earthquake risk, with uncertainty",
        x=0.01,
        ha="left",
        fontsize=15,
        fontweight="bold",
        color=DARK,
    )
    fig.text(
        0.01,
        0.015,
        "Prioritises where an engineer goes first. " + STAMP,
        fontsize=8,
        color=GREY,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    path = IMG / "social_preview.png"
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    print("ok", N_SAMPLES, [round(w, 1) for w in widths])


if __name__ == "__main__":
    main()
