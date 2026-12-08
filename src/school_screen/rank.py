"""Portfolio ranking with top-k probabilities and rank intervals.

Ranks are positions (1 is highest risk) among the buildings supplied;
top-k probabilities are dimensionless probabilities. Both are computed
from the Monte Carlo samples of the annual damage probabilities, so the
rank intervals represent propagated epistemic uncertainty. Provenance is
inherited from the risk inputs (`SYNTHETIC` or `ILLUSTRATIVE` propagate).
Ranking prioritises inspection by an engineer; it gives no verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from koinon_schema import Provenance, Quantity, combine

from school_screen.risk import BuildingRisk


@dataclass(frozen=True)
class BuildingRank:
    """Ranking summary with uncertainty for one building (never a single bare score).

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
    """

    building_id: str
    top_k_prob: Quantity
    rank_interval: tuple[int, int]
    median_rank: float
    provenance: Provenance


def rank_buildings(
    risks: list[BuildingRisk],
    damage_state: str,
    k: int = 3,
    seed: int = 0,
) -> list[BuildingRank]:
    """Compute top-k probability and 5%-95% rank interval for each building.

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
    """
    if not risks:
        return []
    n = len(risks)
    k_eff = max(1, min(k, n))
    rng = np.random.default_rng(seed)

    sample_lists = [
        r.damage_risks[damage_state].samples or [r.damage_risks[damage_state].value] for r in risks
    ]
    n_samples = min(len(s) for s in sample_lists)
    matrix = np.asarray([s[:n_samples] for s in sample_lists], dtype=float)  # (n, n_samples)

    # Add infinitesimal random jitter for unbiased tie-breaking (K3).
    tie_breaker = rng.uniform(0.0, 1.0, size=matrix.shape)
    ranks = np.empty((n, n_samples), dtype=int)
    for s in range(n_samples):
        # Sort descending by risk, then by tie_breaker
        order = np.lexsort((-tie_breaker[:, s], -matrix[:, s]))
        for rank_pos, b_idx in enumerate(order, start=1):
            ranks[b_idx, s] = rank_pos

    results: list[BuildingRank] = []
    for i, r in enumerate(risks):
        b_ranks = ranks[i]
        in_top_k = (b_ranks <= k_eff).astype(float)
        p_hat = float(np.mean(in_top_k))
        # Normal-approx 90% interval clamped to [0, 1] for Uncertainty Rule 6
        se = float(np.sqrt(max(0.0, p_hat * (1.0 - p_hat)) / max(1, n_samples)))
        p_low = max(0.0, p_hat - 1.645 * se)
        p_high = min(1.0, p_hat + 1.645 * se)

        r_low = int(np.floor(np.quantile(b_ranks, 0.05)))
        r_high = int(np.ceil(np.quantile(b_ranks, 0.95)))
        med_rank = float(np.median(b_ranks))

        prov = combine([r.damage_risks[damage_state].provenance])
        results.append(
            BuildingRank(
                building_id=r.building_id,
                top_k_prob=Quantity(
                    value=p_hat,
                    unit="probability",
                    provenance=prov,
                    std_dev=se,
                    interval=(p_low, p_high),
                    samples=in_top_k.tolist(),
                ),
                rank_interval=(r_low, r_high),
                median_rank=med_rank,
                provenance=prov,
            )
        )

    results.sort(key=lambda item: (-item.top_k_prob.value, item.median_rank, item.building_id))
    return results
