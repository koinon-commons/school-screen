"""Tests for structural typology inference."""

from koinon_schema import Building, Provenance

from school_screen.typology import ILLUSTRATIVE_CLASSES, infer_typology


def test_explicit_structural_class_is_preserved() -> None:
    b = Building(id="B1", structural_class={"ILL_CLASS_B": 1.0})
    res = infer_typology(b)
    assert res.probabilities == {"ILL_CLASS_B": 1.0}
    assert res.provenance == Provenance.MEASURED


def test_missing_fields_use_illustrative_uniform_prior() -> None:
    b = Building(id="B2")
    res = infer_typology(b)
    assert res.provenance == Provenance.ILLUSTRATIVE
    assert set(res.probabilities.keys()) == set(ILLUSTRATIVE_CLASSES)
    assert abs(sum(res.probabilities.values()) - 1.0) < 1e-9
    for p in res.probabilities.values():
        assert abs(p - 1.0 / 3.0) < 1e-9
