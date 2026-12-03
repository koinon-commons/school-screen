"""Tests for hazard sources and eqhazard stub."""

from pathlib import Path

import pytest
from koinon_schema import Building, Provenance

from school_screen.eqhazard_adapter import get_eqhazard_curve
from school_screen.hazard import FileHazardSource, SyntheticHazardSource


def test_file_hazard_source_csv(tmp_path: Path) -> None:
    p = tmp_path / "haz.csv"
    p.write_text("im,rate\n0.1,0.02\n0.5,0.002\n1.0,0.0002\n", encoding="utf-8")
    src = FileHazardSource(p)
    curve = src.get_hazard_curve(Building(id="B1"))
    assert curve.im_values == [0.1, 0.5, 1.0]
    assert curve.rate_samples == [[0.02, 0.002, 0.0002]]


def test_synthetic_hazard_source_seeded() -> None:
    src = SyntheticHazardSource(n_samples=10)
    b = Building(id="B1")
    c1 = src.get_hazard_curve(b, seed=42)
    c2 = src.get_hazard_curve(b, seed=42)
    assert c1.provenance == Provenance.SYNTHETIC
    assert c1.rate_samples == c2.rate_samples


def test_eqhazard_stub_raises() -> None:
    with pytest.raises(NotImplementedError, match="eqhazard was not installed at build time"):
        get_eqhazard_curve(Building(id="B1"))
