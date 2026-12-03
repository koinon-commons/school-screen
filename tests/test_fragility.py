"""Tests for fragility registry and lognormal evaluation."""

from pathlib import Path

import numpy as np
from koinon_schema import Provenance

from school_screen.fragility import FragilityCurve, FragilityRegistry


def test_fragility_median_gives_half_probability() -> None:
    c = FragilityCurve(structural_class="X", damage_state="DS1", median=0.4, beta=0.5)
    probs = c.evaluate(np.array([0.0, 0.4]))
    assert probs[0] == 0.0
    assert abs(probs[1] - 0.5) < 1e-12


def test_load_illustrative_registry() -> None:
    ex = Path(__file__).resolve().parent.parent / "examples" / "fragility_illustrative.json"
    reg = FragilityRegistry.from_json(ex)
    assert reg.provenance == Provenance.ILLUSTRATIVE
    assert "DS1_MODERATE" in reg.damage_states
    assert reg.get("ILL_CLASS_A", "DS1_MODERATE").provenance == Provenance.ILLUSTRATIVE
