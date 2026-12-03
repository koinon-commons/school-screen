"""Acceptance tests K1-K8 for school-screen."""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from koinon_schema import Assessment, Building, Provenance
from scipy import integrate

from school_screen.cli import main
from school_screen.fragility import FragilityCurve, FragilityRegistry
from school_screen.hazard import HazardCurve, SyntheticHazardSource
from school_screen.rank import rank_buildings
from school_screen.risk import compute_building_risk
from school_screen.typology import infer_typology
from school_screen.voi import compute_voi

ROOT = Path(__file__).resolve().parent.parent
FRAGILITY_FILE = ROOT / "examples" / "fragility_illustrative.json"


def test_K1_point_hazard_fixed_fragility_matches_quadrature() -> None:
    im = [0.05, 0.1, 0.2, 0.5, 1.0, 2.0]
    k0, k = 1e-4, 2.2
    rates = [k0 * (x ** (-k)) for x in im]
    haz = HazardCurve(
        im_values=im, rate_samples=[rates], im_unit="g", provenance=Provenance.ASSUMED
    )
    fc = FragilityCurve(structural_class="C1", damage_state="DS1", median=0.4, beta=0.4)
    reg = FragilityRegistry(curves={("C1", "DS1"): fc}, provenance=Provenance.ILLUSTRATIVE)
    typ = infer_typology(Building(id="B1", structural_class={"C1": 1.0}))

    res = compute_building_risk(Building(id="B1"), typ, haz, reg, n_samples=10, seed=1)
    got_prob = res.damage_risks["DS1"].value

    quad_rate, _ = integrate.quad(
        lambda x: float(fc.evaluate(np.array([x]))[0]) * k0 * k * (x ** (-k - 1.0)),
        im[0],
        im[-1],
    )
    quad_rate += float(fc.evaluate(np.array([im[-1]]))[0]) * rates[-1]
    expected_prob = 1.0 - np.exp(-quad_rate)
    assert abs(got_prob - expected_prob) < 1e-4


def test_K2_monte_carlo_seeded_and_converges() -> None:
    reg = FragilityRegistry.from_json(FRAGILITY_FILE)
    haz = SyntheticHazardSource(n_samples=64).get_hazard_curve(Building(id="B1"), seed=5)
    b = Building(id="B1")
    typ = infer_typology(b)

    r_a = compute_building_risk(b, typ, haz, reg, n_samples=100, seed=77)
    r_b = compute_building_risk(b, typ, haz, reg, n_samples=100, seed=77)
    assert r_a.damage_risks["DS2_EXTENSIVE"].value == r_b.damage_risks["DS2_EXTENSIVE"].value
    assert r_a.damage_risks["DS2_EXTENSIVE"].samples == r_b.damage_risks["DS2_EXTENSIVE"].samples

    ref = compute_building_risk(b, typ, haz, reg, n_samples=3000, seed=999)
    ref_val = ref.damage_risks["DS2_EXTENSIVE"].value

    errs_small = [
        abs(
            compute_building_risk(b, typ, haz, reg, n_samples=25, seed=100 + s)
            .damage_risks["DS2_EXTENSIVE"]
            .value
            - ref_val
        )
        for s in range(12)
    ]
    errs_large = [
        abs(
            compute_building_risk(b, typ, haz, reg, n_samples=400, seed=200 + s)
            .damage_risks["DS2_EXTENSIVE"]
            .value
            - ref_val
        )
        for s in range(12)
    ]
    assert float(np.mean(errs_large)) < float(np.mean(errs_small))


def test_K3_identical_buildings_equal_top_k_probability() -> None:
    reg = FragilityRegistry.from_json(FRAGILITY_FILE)
    haz_src = SyntheticHazardSource(n_samples=32)
    n, k = 4, 2
    buildings = [Building(id=f"B{i}", structural_class={"ILL_CLASS_B": 1.0}) for i in range(n)]
    haz = haz_src.get_hazard_curve(buildings[0], seed=12)
    risks = [
        compute_building_risk(b, infer_typology(b), haz, reg, n_samples=300, seed=50 + i)
        for i, b in enumerate(buildings)
    ]
    ranked = rank_buildings(risks, damage_state="DS2_EXTENSIVE", k=k, seed=12)
    for item in ranked:
        assert abs(item.top_k_prob.value - (k / n)) < 0.12


def test_K4_removing_field_never_narrows_rank_interval() -> None:
    reg = FragilityRegistry.from_json(FRAGILITY_FILE)
    haz = SyntheticHazardSource(n_samples=16).get_hazard_curve(Building(id="X"), seed=3)

    portfolio_full = [
        Building(id="TARGET", year_built=1980, storeys=2, structural_class={"ILL_CLASS_B": 1.0}),
        Building(id="PEER_1", structural_class={"ILL_CLASS_A": 0.5, "ILL_CLASS_B": 0.5}),
        Building(id="PEER_2", structural_class={"ILL_CLASS_B": 0.5, "ILL_CLASS_C": 0.5}),
        Building(id="PEER_3", structural_class={"ILL_CLASS_B": 1.0}),
    ]
    portfolio_missing = [
        Building(id="TARGET", year_built=1980, storeys=2),
        *portfolio_full[1:],
    ]

    risks_full = [
        compute_building_risk(b, infer_typology(b), haz, reg, n_samples=400, seed=10 + i)
        for i, b in enumerate(portfolio_full)
    ]
    risks_missing = [
        compute_building_risk(b, infer_typology(b), haz, reg, n_samples=400, seed=10 + i)
        for i, b in enumerate(portfolio_missing)
    ]

    rank_full = {
        r.building_id: r for r in rank_buildings(risks_full, "DS2_EXTENSIVE", k=2, seed=42)
    }["TARGET"]
    rank_missing = {
        r.building_id: r for r in rank_buildings(risks_missing, "DS2_EXTENSIVE", k=2, seed=42)
    }["TARGET"]

    width_full = rank_full.rank_interval[1] - rank_full.rank_interval[0]
    width_missing = rank_missing.rank_interval[1] - rank_missing.rank_interval[0]
    assert width_missing >= width_full


def test_K5_voi_ranks_class_determining_field_above_no_effect() -> None:
    reg = FragilityRegistry.from_json(FRAGILITY_FILE)
    haz_src = SyntheticHazardSource(n_samples=16)
    buildings = [
        Building(id="B1", year_built=1965, storeys=2),
        Building(id="B2", structural_class={"ILL_CLASS_B": 1.0}),
    ]
    risks = [
        compute_building_risk(
            b,
            infer_typology(b),
            haz_src.get_hazard_curve(b, seed=10 + i),
            reg,
            n_samples=80,
            seed=10 + i,
        )
        for i, b in enumerate(buildings)
    ]
    items = compute_voi(
        buildings, risks, haz_src, reg, damage_state="DS2_EXTENSIVE", k=1, n_samples=80, seed=10
    )
    b1_fields = [it.field for it in items if it.building_id == "B1"]
    assert b1_fields.index("structural_class") < b1_fields.index("floor_area")


def test_K6_quickstart_runs_offline_and_writes_assessments(tmp_path: Path) -> None:
    out = tmp_path / "out"
    rc = main(
        [
            "run",
            str(ROOT / "examples" / "inventory.csv"),
            "--hazard",
            str(ROOT / "examples" / "hazard.csv"),
            "--out",
            str(out),
            "--samples",
            "80",
        ]
    )
    assert rc == 0
    raw = json.loads((out / "assessments.json").read_text(encoding="utf-8"))
    assert len(raw) == 5
    for item in raw:
        Assessment.model_validate(item)


def test_K7_illustrative_banner_on_every_report_page(tmp_path: Path) -> None:
    out = tmp_path / "out"
    main(
        [
            "run",
            str(ROOT / "examples" / "inventory.csv"),
            "--hazard",
            str(ROOT / "examples" / "hazard.csv"),
            "--out",
            str(out),
            "--samples",
            "50",
        ]
    )
    html_pages = [out / "index.html", *sorted((out / "buildings").glob("*.html"))]
    assert len(html_pages) == 6
    for page in html_pages:
        content = page.read_text(encoding="utf-8")
        assert "PROVENANCE NOTICE (ILLUSTRATIVE)" in content


def test_K8_forbidden_verdict_phrases() -> None:
    src_dir = ROOT / "src" / "school_screen"
    forbidden = [
        re.compile(r"\bsafe\b", re.IGNORECASE),
        re.compile(r"unsafe\s+to\s+occupy", re.IGNORECASE),
        re.compile(r"\bcleared\b", re.IGNORECASE),
        re.compile(r"\bcondemned\b", re.IGNORECASE),
    ]
    for path in src_dir.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".html", ".txt", ".md"}:
            text = path.read_text(encoding="utf-8")
            for pat in forbidden:
                m = pat.search(text)
                assert m is None, f"Forbidden phrase {m.group(0)!r} in {path}"
