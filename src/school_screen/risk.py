"""Seismic risk integration with seeded Monte Carlo uncertainty propagation.

Combines a hazard curve (annual exceedance rate, 1/yr, versus intensity
in g), a structural class distribution and fragility curves into the
annual probability of reaching each damage state (a probability per
year, carried with the unit label "1/year"). Uncertainty is propagated by seeded Monte
Carlo over class, hazard sample and fragility parameters; the seed is
part of the output. The provenance of every result is the combination of
its inputs' tags, so any `SYNTHETIC` or `ILLUSTRATIVE` input makes the
result carry that tag.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from koinon_schema import Building, Provenance, Quantity, combine

from school_screen.fragility import FragilityCurve, FragilityRegistry
from school_screen.hazard import HazardCurve
from school_screen.typology import TypologyResult


def integrate_annual_rate(
    im_values: np.ndarray,
    rates: np.ndarray,
    curve: FragilityCurve,
    median: float,
    beta: float,
    n_grid: int = 512,
) -> float:
    """Integrate hazard exceedance rate with lognormal fragility over IM.

    Parameters
    ----------
    im_values : numpy.ndarray
        Strictly increasing IM levels, in g (or the curve's IM unit).
    rates : numpy.ndarray
        Annual exceedance rates (1/yr) at ``im_values``.
    curve : FragilityCurve
        Curve whose ``evaluate`` supplies the damage probability.
    median : float
        Fragility median in IM units for this draw.
    beta : float
        Fragility lognormal standard deviation (dimensionless) for this
        draw.
    n_grid : int, optional
        Number of log-spaced integration points.

    Returns
    -------
    float
        Annual rate (1/yr) of reaching the damage state for one
        hazard sample and one parameter draw. It inherits the tags of the
        hazard and fragility inputs. It is a single draw with no
        uncertainty of its own; the caller's sampling provides it.
    """
    x_min = float(im_values[0])
    x_max = float(im_values[-1])
    grid = np.geomspace(x_min, x_max, n_grid)

    # Interpolate exceedance rates in log-rate space where positive.
    pos = rates > 0.0
    if np.all(pos):
        log_rates = np.interp(np.log(grid), np.log(im_values), np.log(rates))
        grid_rates = np.exp(log_rates)
    else:
        grid_rates = np.interp(grid, im_values, rates)

    p_ds = curve.evaluate(grid, median_override=median, beta_override=beta)
    d_rate = np.maximum(0.0, grid_rates[:-1] - grid_rates[1:])
    mid_p = 0.5 * (p_ds[:-1] + p_ds[1:])
    annual_rate = float(np.sum(mid_p * d_rate) + p_ds[-1] * grid_rates[-1])
    return annual_rate


@dataclass(frozen=True)
class BuildingRisk:
    """Annual damage-state risk quantities for one building.

    Attributes
    ----------
    building_id : str
        Identifier of the building.
    damage_risks : dict
        Damage state to `Quantity`: annual probability, unit "1/year",
        with Monte Carlo samples, standard deviation and a 5%-95%
        interval. The interval represents combined uncertainty in
        structural class, hazard and fragility parameters, not
        measurement error.
    overall_provenance : Provenance
        Combined tag of all inputs.
    seed : int
        Random seed used.
    """

    building_id: str
    damage_risks: dict[str, Quantity]
    overall_provenance: Provenance
    seed: int


def compute_building_risk(
    building: Building,
    typology: TypologyResult,
    hazard_curve: HazardCurve,
    fragility: FragilityRegistry,
    n_samples: int = 200,
    seed: int = 0,
) -> BuildingRisk:
    """Compute annual probability of each damage state via Monte Carlo.

    Parameters
    ----------
    building : koinon_schema.Building
        Building being assessed (only its id is used here).
    typology : TypologyResult
        Class probabilities (dimensionless).
    hazard_curve : HazardCurve
        Annual exceedance rates (1/yr) at IM levels (g).
    fragility : FragilityRegistry
        Curves per class and damage state.
    n_samples : int, optional
        Number of Monte Carlo draws.
    seed : int, optional
        Random seed; recorded in the result.

    Returns
    -------
    BuildingRisk
        Annual probabilities (1/year) per damage state with samples, a
        5%-95% interval and standard deviation. The provenance of each
        quantity combines typology, hazard and fragility tags, so it is
        `SYNTHETIC` or `ILLUSTRATIVE` whenever any input is. The
        interval represents epistemic uncertainty from class, hazard and
        fragility parameters; it is not a confidence interval on
        observed damage. This is a screening quantity for prioritising
        inspection, not a statement about any building's condition.
    """
    rng = np.random.default_rng(seed)
    im_arr = np.asarray(hazard_curve.im_values, dtype=float)
    haz_samples = np.asarray(hazard_curve.rate_samples, dtype=float)
    n_haz = haz_samples.shape[0]

    classes = list(typology.probabilities.keys())
    class_probs = np.asarray([typology.probabilities[c] for c in classes], dtype=float)
    class_probs = class_probs / np.sum(class_probs)

    chosen_classes = rng.choice(classes, size=n_samples, p=class_probs)
    chosen_haz_idx = rng.integers(0, n_haz, size=n_samples)
    z_med = rng.normal(0.0, 1.0, size=n_samples)
    z_beta = rng.normal(0.0, 1.0, size=n_samples)

    damage_risks: dict[str, Quantity] = {}
    all_provs: list[Provenance] = [typology.provenance, hazard_curve.provenance]

    for ds in fragility.damage_states:
        probs = np.empty(n_samples, dtype=float)
        ds_provs: list[Provenance] = [typology.provenance, hazard_curve.provenance]
        for i in range(n_samples):
            cls_name = str(chosen_classes[i])
            f_curve = fragility.get(cls_name, ds)
            ds_provs.append(f_curve.provenance)
            med_i = (
                f_curve.median * float(np.exp(f_curve.median_log_std * z_med[i]))
                if f_curve.median_log_std > 0.0
                else f_curve.median
            )
            beta_i = (
                max(0.05, f_curve.beta + f_curve.beta_std * float(z_beta[i]))
                if f_curve.beta_std > 0.0
                else f_curve.beta
            )
            lam = integrate_annual_rate(
                im_arr, haz_samples[chosen_haz_idx[i]], f_curve, med_i, beta_i
            )
            probs[i] = float(1.0 - np.exp(-lam))

        ds_prov = combine(ds_provs)
        all_provs.append(ds_prov)
        q_low = float(np.quantile(probs, 0.05))
        q_high = float(np.quantile(probs, 0.95))
        damage_risks[ds] = Quantity(
            value=float(np.mean(probs)),
            unit="1/year",
            provenance=ds_prov,
            std_dev=float(np.std(probs)),
            samples=probs.tolist(),
            interval=(q_low, q_high),
        )

    return BuildingRisk(
        building_id=building.id,
        damage_risks=damage_risks,
        overall_provenance=combine(all_provs),
        seed=seed,
    )
