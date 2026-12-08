"""Lognormal fragility curve registry and evaluation.

Fragility curves map a ground-motion intensity measure (IM, in the units
declared by the hazard curve, normally g for spectral acceleration) to the
probability of reaching or exceeding a damage state. Every curve and every
registry carries a provenance tag (`MEASURED`, `ASSUMED`, `DEFAULT`,
`SYNTHETIC` or `ILLUSTRATIVE`). Curves loaded without a tag are tagged
`ILLUSTRATIVE`. The ``median_log_std`` and ``beta_std`` fields represent
epistemic uncertainty in the curve parameters (one standard deviation of
the natural log of the median, and one standard deviation of the
log-standard-deviation), not variability between buildings.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from koinon_schema import Provenance
from scipy.special import ndtr


@dataclass(frozen=True)
class FragilityCurve:
    """Lognormal fragility parameters for one structural class and damage state.

    Attributes
    ----------
    structural_class : str
        Structural class label (dimensionless identifier).
    damage_state : str
        Damage state label (dimensionless identifier).
    median : float
        Median intensity at which the damage state is reached, in IM units
        (normally g). Provenance: the curve's ``provenance`` field.
    beta : float
        Lognormal standard deviation of the capacity (natural-log units,
        dimensionless). Aleatory spread of the curve.
    median_log_std : float
        Epistemic standard deviation of ln(median), dimensionless. Zero
        means no parameter uncertainty was supplied.
    beta_std : float
        Epistemic standard deviation of ``beta``, dimensionless.
    provenance : Provenance
        Provenance tag of all parameters; defaults to `ILLUSTRATIVE`.
    """

    structural_class: str
    damage_state: str
    median: float
    beta: float
    median_log_std: float = 0.0
    beta_std: float = 0.0
    provenance: Provenance = Provenance.ILLUSTRATIVE

    def evaluate(
        self,
        im: np.ndarray,
        median_override: float | None = None,
        beta_override: float | None = None,
    ) -> np.ndarray:
        """Return exceedance probability P(DS >= d | IM = im).

        Parameters
        ----------
        im : numpy.ndarray
            Intensity measure values, in IM units (normally g).
        median_override : float, optional
            Replacement median in IM units, used to propagate parameter
            uncertainty by sampling.
        beta_override : float, optional
            Replacement lognormal standard deviation (dimensionless).

        Returns
        -------
        numpy.ndarray
            Probabilities in [0, 1], same shape as ``im``. Carries this
            curve's provenance tag. A single call gives a point value
            for one parameter draw; the spread across draws made by the
            caller represents epistemic parameter uncertainty. Entries
            with ``im <= 0`` return 0.
        """
        med = self.median if median_override is None else median_override
        b = self.beta if beta_override is None else beta_override
        im_arr = np.asarray(im, dtype=float)
        out = np.zeros_like(im_arr, dtype=float)
        pos = im_arr > 0.0
        out[pos] = ndtr((np.log(im_arr[pos]) - np.log(med)) / b)
        return out


@dataclass(frozen=True)
class FragilityRegistry:
    """Collection of fragility curves keyed by (structural_class, damage_state).

    Attributes
    ----------
    curves : dict
        Mapping from (structural class, damage state) to curve.
    provenance : Provenance
        Provenance tag of the registry as a whole; individual curves may
        carry their own tag.
    """

    curves: dict[tuple[str, str], FragilityCurve]
    provenance: Provenance

    @property
    def damage_states(self) -> list[str]:
        """Sorted damage state labels present in the registry.

        Returns
        -------
        list of str
            Dimensionless labels. No uncertainty applies.
        """
        return sorted({ds for _, ds in self.curves})

    def get(self, structural_class: str, damage_state: str) -> FragilityCurve:
        """Look up one curve.

        Parameters
        ----------
        structural_class : str
            Structural class label.
        damage_state : str
            Damage state label.

        Returns
        -------
        FragilityCurve
            The curve, with its own provenance tag and parameter
            uncertainty fields (median in IM units, normally g).

        Raises
        ------
        KeyError
            If the pair is not in the registry.
        """
        return self.curves[(structural_class, damage_state)]

    @classmethod
    def from_json(cls, path: Path) -> FragilityRegistry:
        """Load a registry from a JSON file.

        Parameters
        ----------
        path : pathlib.Path
            JSON file with a ``curves`` list; medians in IM units
            (normally g), betas dimensionless.

        Returns
        -------
        FragilityRegistry
            Registry whose provenance is read from the file, defaulting
            to `ILLUSTRATIVE` when absent. Per-curve tags default to the
            registry tag. ``median_log_std`` and ``beta_std`` default to
            zero, meaning no parameter uncertainty was supplied.
        """
        raw = json.loads(path.read_text(encoding="utf-8"))
        reg_prov = Provenance(raw.get("provenance", Provenance.ILLUSTRATIVE.value))
        curves: dict[tuple[str, str], FragilityCurve] = {}
        for item in raw["curves"]:
            c_prov = Provenance(item.get("provenance", reg_prov.value))
            curve = FragilityCurve(
                structural_class=str(item["structural_class"]),
                damage_state=str(item["damage_state"]),
                median=float(item["median"]),
                beta=float(item["beta"]),
                median_log_std=float(item.get("median_log_std", 0.0)),
                beta_std=float(item.get("beta_std", 0.0)),
                provenance=c_prov,
            )
            curves[(curve.structural_class, curve.damage_state)] = curve
        return cls(curves=curves, provenance=reg_prov)
