"""Lognormal fragility curve registry and evaluation."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from koinon_schema import Provenance
from scipy.special import ndtr


@dataclass(frozen=True)
class FragilityCurve:
    """Lognormal fragility parameters for one structural class and damage state."""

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
        """Return exceedance probability P(DS >= d | IM = im)."""
        med = self.median if median_override is None else median_override
        b = self.beta if beta_override is None else beta_override
        im_arr = np.asarray(im, dtype=float)
        out = np.zeros_like(im_arr, dtype=float)
        pos = im_arr > 0.0
        out[pos] = ndtr((np.log(im_arr[pos]) - np.log(med)) / b)
        return out


@dataclass(frozen=True)
class FragilityRegistry:
    """Collection of fragility curves keyed by (structural_class, damage_state)."""

    curves: dict[tuple[str, str], FragilityCurve]
    provenance: Provenance

    @property
    def damage_states(self) -> list[str]:
        return sorted({ds for _, ds in self.curves})

    def get(self, structural_class: str, damage_state: str) -> FragilityCurve:
        return self.curves[(structural_class, damage_state)]

    @classmethod
    def from_json(cls, path: Path) -> FragilityRegistry:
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
