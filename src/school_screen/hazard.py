"""Hazard curve protocol and file/synthetic implementations.

A hazard curve gives the annual rate of exceeding each intensity measure
(IM) level at a site. IM values are in the unit named by ``im_unit``
(normally g); rates are per year (1/yr). The provenance tag of every
curve is `ASSUMED` for user files without a tag, the tag in the file when
present, and `SYNTHETIC` for generated curves. Uncertainty is carried as
a set of rate samples (epistemic uncertainty across hazard model
branches or draws), never as a single bare curve.
"""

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
    """Seismic hazard curve: annual exceedance rate vs intensity measure with uncertainty.

    Attributes
    ----------
    im_values : list of float
        Strictly increasing intensity measure levels, in ``im_unit``.
    rate_samples : list of list of float
        One row per sample; each row gives annual exceedance rates (1/yr)
        at ``im_values``. The spread across rows represents epistemic
        uncertainty in the hazard model, not year-to-year variability.
    im_unit : str
        Unit of the intensity measure, normally ``"g"``.
    provenance : Provenance
        Provenance tag of the rates.
    seed : int, optional
        Seed used to generate the samples, when they were generated.
    """

    im_values: list[float]
    rate_samples: list[list[float]]
    im_unit: str
    provenance: Provenance
    seed: int | None = None

    def __post_init__(self) -> None:
        """Validate shape, ordering and sign of the curve.

        Raises
        ------
        ValueError
            If fewer than two IM points, IM values are not strictly
            increasing, no samples are given, a sample has the wrong
            length, or any rate is negative.
        """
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
        """Return a HazardCurve for the given building.

        Parameters
        ----------
        building : koinon_schema.Building
            Building whose site the curve describes.
        seed : int, optional
            Seed for any random generation; recorded on the curve.

        Returns
        -------
        HazardCurve
            Rates in 1/yr at IM levels in ``im_unit``, with the source's
            provenance tag and a set of samples representing epistemic
            uncertainty.
        """
        ...


class FileHazardSource:
    """Load a hazard curve from a user-supplied CSV or JSON file.

    Parameters
    ----------
    path : pathlib.Path
        CSV (columns ``im`` and ``rate`` or ``rate_*``) or JSON file.
        IM in g unless the JSON names another ``im_unit``; rates in 1/yr.
    provenance : Provenance, optional
        Tag applied when the file carries none; defaults to `ASSUMED`.
    """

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
        """Return the curve loaded from the file, whatever the building.

        Parameters
        ----------
        building : koinon_schema.Building
            Ignored; one file describes one site.
        seed : int, optional
            Ignored; the file is not resampled.

        Returns
        -------
        HazardCurve
            Rates in 1/yr at IM in ``im_unit``. Provenance is the tag in
            the file or the constructor default. Uncertainty is the spread
            across the file's rate samples; a single-sample file carries
            no uncertainty information.
        """
        return self._curve


class SyntheticHazardSource:
    """Generate seeded synthetic hazard curves for tests and demos.

    Parameters
    ----------
    n_samples : int, optional
        Number of rate samples per curve.
    """

    def __init__(self, n_samples: int = 32) -> None:
        self.n_samples = n_samples

    def get_hazard_curve(self, building: Building, seed: int | None = None) -> HazardCurve:
        """Generate a seeded synthetic curve.

        Parameters
        ----------
        building : koinon_schema.Building
            Ignored; the same shape is produced for every building.
        seed : int, optional
            Random seed; 0 when omitted. Recorded on the curve.

        Returns
        -------
        HazardCurve
            IM in g, rates in 1/yr, tagged `SYNTHETIC`. The samples are
            the base curve times lognormal factors (sigma 0.25 in
            natural-log units); that spread is an invented stand-in for
            epistemic uncertainty and has no physical basis.
        """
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
