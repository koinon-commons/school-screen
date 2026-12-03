"""Tests for report generation and CLI quickstart."""

import json
from pathlib import Path

from koinon_schema import Assessment

from school_screen.cli import main


def test_cli_quickstart_writes_reports_and_valid_assessments(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parent.parent
    inv = root / "examples" / "inventory.csv"
    haz = root / "examples" / "hazard.csv"
    out = tmp_path / "out"

    rc = main(["run", str(inv), "--hazard", str(haz), "--out", str(out), "--samples", "60"])
    assert rc == 0
    assert (out / "index.html").exists()
    assert (out / "measure_next.json").exists()
    raw = json.loads((out / "assessments.json").read_text(encoding="utf-8"))
    assert len(raw) == 5
    for item in raw:
        Assessment.model_validate(item)
