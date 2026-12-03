"""Tests for risk integration and Monte Carlo propagation."""

import numpy as np
from koinon_schema import Building, Provenance
from scipy import integrate

from school_screen.fragility import FragilityCurve, FragilityRegistry
from school_screen.hazard import HazardCurve
from school_screen.risk import compute_building_risk
from school_screen.typology import TypologyResult


def test_risk_deterministic_matches_quadrature() -> None:
    im = [0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
    k0, k = 1e-4, 2.2
    rates = [k0 * (x ** (-k)) for x in im]
    haz = HazardCurve(
        im_values=im, rate_samples=[rates], im_unit="g", provenance=Provenance.ASSUMED
    )
    fc = FragilityCurve(structural_class="C1", damage_state="DS1", median=0.4, beta=0.4)
    reg = FragilityRegistry(curves={("C1", "DS1"): fc}, provenance=Provenance.ILLUSTRATIVE)
    typ = TypologyResult(probabilities={"C1": 1.0}, provenance=Provenance.MEASURED)

    res = compute_building_risk(Building(id="B1"), typ, haz, reg, n_samples=10, seed=1)
    got_prob = res.damage_risks["DS1"].value

    # Analytic derivative: |d(lambda)/dx| = k0 * k * x^(-k-1)
    quad_rate, _ = integrate.quad(
        lambda x: float(fc.evaluate(np.array([x]))[0]) * k0 * k * (x ** (-k - 1.0)),
        im[0],
        im[-1],
    )
    quad_rate += float(fc.evaluate(np.array([im[-1]]))[0]) * rates[-1]
    expected_prob = 1.0 - np.exp(-quad_rate)
    assert abs(got_prob - expected_prob) < 1e-4
