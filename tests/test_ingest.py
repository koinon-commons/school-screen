"""Tests for inventory ingestion."""

from pathlib import Path

from school_screen.ingest import load_inventory


def test_ingest_csv_reports_missing_without_dropping(tmp_path: Path) -> None:
    csv_path = tmp_path / "inv.csv"
    csv_path.write_text(
        "id,latitude,longitude,year_built,storeys,structural_class,floor_area,occupancy_count\n"
        "B1,37.7,-122.4,1975,2,ILL_CLASS_A,1200,300\n"
        "B2,,,,,,,\n",
        encoding="utf-8",
    )
    res = load_inventory(csv_path)
    assert len(res.buildings) == 2
    assert res.missing_fields["B1"] == []
    assert "year_built" in res.missing_fields["B2"]
    assert "structural_class" in res.missing_fields["B2"]


def test_ingest_geojson_point_features(tmp_path: Path) -> None:
    gj = tmp_path / "inv.geojson"
    gj.write_text(
        '{"type":"FeatureCollection","features":[{"type":"Feature",'
        '"geometry":{"type":"Point","coordinates":[-122.4,37.7]},'
        '"properties":{"id":"G1","year_built":1980}}]}',
        encoding="utf-8",
    )
    res = load_inventory(gj)
    assert len(res.buildings) == 1
    assert res.buildings[0].location is not None
    assert res.buildings[0].location.latitude == 37.7
    assert "storeys" in res.missing_fields["G1"]
