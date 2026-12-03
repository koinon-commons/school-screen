"""Hazard curve protocol and file/synthetic implementations."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import numpy as np
from koinon_schema import Building, Provenance


@dataclass(frozen=True)
class HazardCurve:
    """Seismic hazard curve: annual exceedance rate vs intensity measure with uncertainty."""

    im_values: list[float]
    rate_samples: list[list[float]]
    im_unit: str
    provenance: Provenance
    seed: int | None = None

    def __post_init__(self) -> None:
        if len(self.im_values) < 2:
            raise ValueError("HazardCurve requires at least 2 intensity points.")
        if any(b <= a for a, b in zip(self.im_values, self.im_values[1:])):
            raise ValueError("im_values must be strictly increasing.")
        if not self.rate_samples:
            raise ValueError("rate_samples must not be empty.")
        n = len(self.im_values)
        for sample in self.rate_samples:
            if len(sample) != n:
                raise ValueError("Each rate sample must match len(im_values).")
            if any(r < 0.0 for r in sample):
                raise ValueError("Exceedance rates must be non-negative.")


class HazardSource(Protocol):
    """Protocol for obtaining a seismic hazard curve for a building."""

    def get_hazard_curve(self, building: Building, seed: int | None = None) -> HazardCurve:
        """Return a HazardCurve for the given building."""
        ...


class FileHazardSource:
    """Load a hazard curve from a user-supplied CSV or JSON file."""

    def __init__(self, path: Path, provenance: Provenance = Provenance.ASSUMED) -> None:
        self.path = path
        self.provenance = provenance
        self._curve = self._load()

    def _load(self) -> HazardCurve:
        suffix = self.path.suffix.lower()
        if suffix == ".json":
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            prov = Provenance(raw.get("provenance", self.provenance.value))
            return HazardCurve(
                im_values=[float(x) for x in raw["im_values"]],
                rate_samples=[[float(v) for v in row] for row in raw["rate_samples"]],
                im_unit=str(raw.get("im_unit", "g")),
                provenance=prov,
                seed=raw.get("seed"),
            )

        if suffix == ".csv":
            with self.path.open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                rows = list(reader)
            if not rows:
                raise ValueError(f"Empty hazard CSV: {self.path}")
            im_vals = [float(r["im"]) for r in rows]
            fieldnames = list(rows[0].keys())
            sample_cols = [c for c in fieldnames if c.startswith("rate_")]
            if sample_cols:
                samples = [[float(r[col]) for r in rows] for col in sample_cols]
            elif "rate" in fieldnames:
                samples = [[float(r["rate"]) for r in rows]]
            else:
                raise ValueError("Hazard CSV must have 'rate' or 'rate_*' columns.")
            return HazardCurve(
                im_values=im_vals,
                rate_samples=samples,
                im_unit="g",
                provenance=self.provenance,
            )

        raise ValueError(f"Unsupported hazard file format: {self.path.suffix}")

    def get_hazard_curve(self, building: Building, seed: int | None = None) -> HazardCurve:
        return self._curve


class SyntheticHazardSource:
    """Generate seeded synthetic hazard curves for tests and demos."""

    def __init__(self, n_samples: int = 32) -> None:
        self.n_samples = n_samples

    def get_hazard_curve(self, building: Building, seed: int | None = None) -> HazardCurve:
        use_seed = 0 if seed is None else seed
        rng = np.random.default_rng(use_seed)
        im_vals = [0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.0]
        base = np.array([0.08, 0.03, 0.01, 0.0025, 0.0009, 0.0004, 0.0002])
        factors = rng.lognormal(mean=0.0, sigma=0.25, size=(self.n_samples, 1))
        samples = (base[None, :] * factors).tolist()
        return HazardCurve(
            im_values=im_vals,
            rate_samples=samples,
            im_unit="g",
            provenance=Provenance.SYNTHETIC,
            seed=use_seed,
        )
