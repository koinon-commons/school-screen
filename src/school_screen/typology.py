"""Structural typology inference with explicit illustrative fallback.

Returns a probability distribution over structural classes
(dimensionless). Without a user-supplied rules file the weights are
invented placeholders and are tagged `ILLUSTRATIVE`; any result computed
from them inherits that tag.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from koinon_schema import Building, Provenance

ILLUSTRATIVE_CLASSES = ("ILL_CLASS_A", "ILL_CLASS_B", "ILL_CLASS_C")


@dataclass(frozen=True)
class TypologyResult:
    """Inferred structural class distribution and its provenance.

    Attributes
    ----------
    probabilities : dict
        Structural class label to probability (dimensionless, in [0, 1]).
        The distribution itself represents uncertainty about which class
        the building belongs to.
    provenance : Provenance
        Provenance tag of the distribution.
    """

    probabilities: dict[str, float]
    provenance: Provenance


def _uniform_illustrative() -> dict[str, float]:
    n = len(ILLUSTRATIVE_CLASSES)
    return {cls: 1.0 / n for cls in ILLUSTRATIVE_CLASSES}


def infer_typology(building: Building, sources_dir: Path | None = None) -> TypologyResult:
    """Infer structural class probabilities from building attributes.

    Uses `sources/typology_rules.json` if present; otherwise uses three
    illustrative classes tagged Provenance.ILLUSTRATIVE.

    Parameters
    ----------
    building : koinon_schema.Building
        Building with optional ``year_built`` (calendar year),
        ``storeys`` (count) and ``structural_class``.
    sources_dir : pathlib.Path, optional
        Folder that may hold ``typology_rules.json``.

    Returns
    -------
    TypologyResult
        Class probabilities (dimensionless). Provenance is the recorded
        field tag when the building already has a class, `ASSUMED` for a
        rules file, otherwise `ILLUSTRATIVE`. The spread of the
        distribution is the uncertainty over class; a supplied class is
        returned as given.
    """
    if building.structural_class is not None:
        prov = building.field_provenance.get("structural_class", Provenance.MEASURED)
        return TypologyResult(probabilities=dict(building.structural_class), provenance=prov)

    if sources_dir is not None:
        rules_file = sources_dir / "typology_rules.json"
        if rules_file.exists():
            rules = json.loads(rules_file.read_text(encoding="utf-8"))
            default_probs = rules.get("default")
            if isinstance(default_probs, dict) and default_probs:
                return TypologyResult(
                    probabilities={str(k): float(v) for k, v in default_probs.items()},
                    provenance=Provenance.ASSUMED,
                )

    year = building.year_built
    storeys = building.storeys

    if year is None and storeys is None:
        return TypologyResult(
            probabilities=_uniform_illustrative(), provenance=Provenance.ILLUSTRATIVE
        )

    # Illustrative heuristic weights (not from a real standard; tagged ILLUSTRATIVE).
    if year is not None and storeys is not None:
        if year < 1970:
            probs = {"ILL_CLASS_A": 0.70, "ILL_CLASS_B": 0.20, "ILL_CLASS_C": 0.10}
        elif storeys >= 3:
            probs = {"ILL_CLASS_A": 0.15, "ILL_CLASS_B": 0.70, "ILL_CLASS_C": 0.15}
        else:
            probs = {"ILL_CLASS_A": 0.10, "ILL_CLASS_B": 0.20, "ILL_CLASS_C": 0.70}
    elif year is not None:
        if year < 1970:
            probs = {"ILL_CLASS_A": 0.50, "ILL_CLASS_B": 0.30, "ILL_CLASS_C": 0.20}
        else:
            probs = {"ILL_CLASS_A": 0.20, "ILL_CLASS_B": 0.35, "ILL_CLASS_C": 0.45}
    else:
        assert storeys is not None
        if storeys >= 3:
            probs = {"ILL_CLASS_A": 0.25, "ILL_CLASS_B": 0.50, "ILL_CLASS_C": 0.25}
        else:
            probs = {"ILL_CLASS_A": 0.25, "ILL_CLASS_B": 0.30, "ILL_CLASS_C": 0.45}

    return TypologyResult(probabilities=probs, provenance=Provenance.ILLUSTRATIVE)
