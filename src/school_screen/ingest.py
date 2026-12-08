"""Inventory ingestion from CSV and GeoJSON into Building records.

Units follow the schema: coordinates in decimal degrees, location
precision in metres, floor area in square metres (m2), occupancy as a
count of persons (aggregate only, no individuals). Provenance tags
applied on ingest: locations and floor areas `MEASURED`, occupancy counts
`ASSUMED`. Fields that are absent stay absent (None) and are reported;
nothing is imputed. Location precision (``precision_m``) is the
uncertainty on coordinates; it defaults to 10 m when the file gives none.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from koinon_schema import Building, Location, Provenance, Quantity

TRACKED_FIELDS = (
    "latitude",
    "longitude",
    "year_built",
    "storeys",
    "structural_class",
    "floor_area",
    "occupancy_count",
)


@dataclass
class IngestResult:
    """Result of loading an inventory file without dropping incomplete rows.

    Attributes
    ----------
    buildings : list of koinon_schema.Building
        One record per input row, in file order, with per-field
        provenance as described in the module docstring.
    missing_fields : dict
        Building id to the list of tracked field names that were absent.
    warnings : list of str
        One human-readable line per building with missing fields.
    """

    buildings: list[Building]
    missing_fields: dict[str, list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


def _parse_optional_int(raw: Any) -> int | None:
    if raw is None or str(raw).strip() == "":
        return None
    return int(float(str(raw).strip()))


def _parse_optional_float(raw: Any) -> float | None:
    if raw is None or str(raw).strip() == "":
        return None
    return float(str(raw).strip())


def _parse_structural_class(raw: Any) -> dict[str, float] | None:
    if raw is None:
        return None
    if isinstance(raw, dict):
        return {str(k): float(v) for k, v in raw.items()}
    text = str(raw).strip()
    if not text:
        return None
    if text.startswith("{"):
        parsed = json.loads(text)
        return {str(k): float(v) for k, v in parsed.items()}
    return {text: 1.0}


def _row_to_building(row: dict[str, Any], row_index: int) -> tuple[Building, list[str]]:
    bid = str(row.get("id") or "").strip()
    if not bid:
        raise ValueError(f"Row {row_index} is missing required 'id' field.")

    missing: list[str] = []
    lat = _parse_optional_float(row.get("latitude"))
    lon = _parse_optional_float(row.get("longitude"))
    prec = _parse_optional_float(row.get("precision_m")) or 10.0

    location: Location | None = None
    if lat is not None and lon is not None:
        location = Location(
            latitude=lat,
            longitude=lon,
            precision_m=prec,
            provenance=Provenance.MEASURED,
        )
    else:
        if lat is None:
            missing.append("latitude")
        if lon is None:
            missing.append("longitude")

    year_built = _parse_optional_int(row.get("year_built"))
    if year_built is None:
        missing.append("year_built")

    storeys = _parse_optional_int(row.get("storeys"))
    if storeys is None:
        missing.append("storeys")

    structural_class = _parse_structural_class(row.get("structural_class"))
    if structural_class is None:
        missing.append("structural_class")

    area_val = _parse_optional_float(row.get("floor_area"))
    floor_area: Quantity | None = None
    if area_val is not None:
        floor_area = Quantity(value=area_val, unit="m2", provenance=Provenance.MEASURED)
    else:
        missing.append("floor_area")

    occ_val = _parse_optional_float(row.get("occupancy_count"))
    occupancy_count: Quantity | None = None
    if occ_val is not None:
        occupancy_count = Quantity(value=occ_val, unit="persons", provenance=Provenance.ASSUMED)
    else:
        missing.append("occupancy_count")

    building = Building(
        id=bid,
        location=location,
        year_built=year_built,
        storeys=storeys,
        structural_class=structural_class,
        floor_area=floor_area,
        occupancy_count=occupancy_count,
    )
    return building, missing


def load_inventory(path: Path) -> IngestResult:
    """Load buildings from a CSV or GeoJSON file, reporting every missing field.

    Parameters
    ----------
    path : pathlib.Path
        CSV, GeoJSON or JSON file. Coordinates in decimal degrees,
        ``precision_m`` in metres, ``floor_area`` in m2,
        ``occupancy_count`` in persons.

    Returns
    -------
    IngestResult
        Buildings tagged per field: `MEASURED` for location and floor
        area, `ASSUMED` for occupancy count. Location precision
        (metres, default 10) represents coordinate uncertainty. Missing
        values are reported, never imputed.

    Raises
    ------
    ValueError
        If the file format is unsupported or a row has no ``id``.
    """
    suffix = path.suffix.lower()
    rows: list[dict[str, Any]] = []

    if suffix == ".csv":
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for r in reader:
                rows.append(dict(r))
    elif suffix in {".geojson", ".json"}:
        payload = json.loads(path.read_text(encoding="utf-8"))
        features = payload.get("features", [])
        for feat in features:
            props = dict(feat.get("properties") or {})
            geom = feat.get("geometry") or {}
            coords = geom.get("coordinates")
            if geom.get("type") == "Point" and isinstance(coords, list) and len(coords) >= 2:
                props.setdefault("longitude", coords[0])
                props.setdefault("latitude", coords[1])
            rows.append(props)
    else:
        raise ValueError(f"Unsupported inventory format: {path.suffix}")

    buildings: list[Building] = []
    missing_fields: dict[str, list[str]] = {}
    warnings: list[str] = []

    for idx, row in enumerate(rows, start=1):
        building, missing = _row_to_building(row, idx)
        buildings.append(building)
        missing_fields[building.id] = missing
        if missing:
            warnings.append(f"{building.id}: missing {', '.join(missing)}")

    return IngestResult(buildings=buildings, missing_fields=missing_fields, warnings=warnings)
