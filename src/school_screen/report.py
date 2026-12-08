"""Static HTML and Assessment JSON report generation.

Reports show annual damage probabilities (unit "1/year"), top-k
probabilities (dimensionless), rank positions and rank-impact scores
(dimensionless). Each value is written with its provenance tag and its
interval; the intervals are propagated epistemic uncertainty from
typology, hazard and fragility, not measurement error. A visible banner
is printed on any page whose combined provenance is `SYNTHETIC` or
`ILLUSTRATIVE`. Reports prioritise inspection by an engineer and give no
verdicts.
"""

from __future__ import annotations

import html
import json
from datetime import UTC, datetime
from pathlib import Path

from koinon_schema import Assessment, Provenance, Quantity, combine, requires_banner

from school_screen.rank import BuildingRank
from school_screen.risk import BuildingRisk
from school_screen.voi import MeasureNextItem

_BASE_CSS = """
body {
  font-family: system-ui, sans-serif;
  max-width: 960px;
  margin: 2rem auto;
  padding: 0 1rem;
  color: #1f2933;
}
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th, td { border: 1px solid #cbd2d9; padding: 0.5rem; text-align: left; }
th { background: #f0f4f8; }
.provenance-banner {
  background: #fff3cd;
  border: 2px solid #d97706;
  padding: 0.75rem 1rem;
  margin-bottom: 1.5rem;
  font-weight: 600;
}
.note { color: #52606d; font-size: 0.95rem; }
""".strip()


def _banner_html(provenance: Provenance) -> str:
    if not requires_banner(provenance):
        return ""
    return (
        '<div class="provenance-banner">'
        f"PROVENANCE NOTICE ({html.escape(provenance.value)}): "
        "This report includes synthetic or illustrative inputs. "
        "Results are for screening prioritization only and do not represent measured field values."
        "</div>"
    )


def build_assessments(
    risks: list[BuildingRisk],
    ranks: list[BuildingRank],
    missing_fields: dict[str, list[str]],
    method_version: str = "0.1.0",
    timestamp: datetime | None = None,
) -> list[Assessment]:
    """Convert building risks and ranks into validated koinon-schema Assessment records.

    Parameters
    ----------
    risks : list of BuildingRisk
        Annual damage probabilities (1/year) with samples and intervals.
    ranks : list of BuildingRank
        Rank summaries; must include every building in ``risks``.
    missing_fields : dict
        Building id to the list of absent inventory fields.
    method_version : str, optional
        Version string recorded on each assessment.
    timestamp : datetime.datetime, optional
        Time recorded on each assessment; the current UTC time if omitted.

    Returns
    -------
    list of koinon_schema.Assessment
        One per building. Result quantities keep their own units and
        tags (1/year, probability, rank); the interval on each is
        propagated epistemic uncertainty. Input tags record the combined
        risk-model provenance and `MEASURED` or `ASSUMED` inventory
        completeness. The seed is recorded.
    """
    ts = timestamp or datetime.now(UTC)
    rank_map = {r.building_id: r for r in ranks}
    assessments: list[Assessment] = []

    for br in risks:
        rk = rank_map[br.building_id]
        results: dict[str, Quantity] = dict(br.damage_risks)
        results["top_k_probability"] = rk.top_k_prob
        results["rank_median"] = Quantity(
            value=rk.median_rank,
            unit="rank",
            provenance=rk.provenance,
            interval=(float(rk.rank_interval[0]), float(rk.rank_interval[1])),
        )
        inputs_map = {
            "risk_model": br.overall_provenance,
            "inventory_completeness": (
                Provenance.MEASURED
                if not missing_fields.get(br.building_id)
                else Provenance.ASSUMED
            ),
        }
        assessments.append(
            Assessment(
                building_id=br.building_id,
                method_name="school-screen",
                method_version=method_version,
                inputs=inputs_map,
                results=results,
                seed=br.seed,
                timestamp=ts,
            )
        )
    return assessments


def write_reports(
    out_dir: Path,
    risks: list[BuildingRisk],
    ranks: list[BuildingRank],
    voi_items: list[MeasureNextItem],
    missing_fields: dict[str, list[str]],
    warnings: list[str],
    timestamp: datetime | None = None,
) -> list[Assessment]:
    """Write index.html, per-building HTML pages, assessments.json, and measure_next.json.

    Parameters
    ----------
    out_dir : pathlib.Path
        Output directory; created if absent.
    risks : list of BuildingRisk
        Annual damage probabilities (1/year).
    ranks : list of BuildingRank
        Rank summaries (positions, dimensionless probabilities).
    voi_items : list of MeasureNextItem
        Rank-impact scores (dimensionless) for missing fields.
    missing_fields : dict
        Building id to absent inventory fields.
    warnings : list of str
        Ingest warnings to print in the report.
    timestamp : datetime.datetime, optional
        Time recorded on assessments.

    Returns
    -------
    list of koinon_schema.Assessment
        The assessments written to ``assessments.json``. Every page and
        file carries provenance tags; the pages print the provenance
        banner when the combined tag is `SYNTHETIC` or `ILLUSTRATIVE`.
        Intervals are propagated epistemic uncertainty.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    b_dir = out_dir / "buildings"
    b_dir.mkdir(parents=True, exist_ok=True)

    assessments = build_assessments(risks, ranks, missing_fields, timestamp=timestamp)
    overall_prov = combine([a.overall_provenance for a in assessments if a.overall_provenance])
    banner = _banner_html(overall_prov)

    (out_dir / "assessments.json").write_text(
        json.dumps([a.model_dump(mode="json") for a in assessments], indent=2) + "\n",
        encoding="utf-8",
    )

    voi_payload = [
        {
            "building_id": it.building_id,
            "field": it.field,
            "expected_impact": it.expected_impact.model_dump(mode="json"),
            "provenance": it.provenance.value,
        }
        for it in voi_items
    ]
    (out_dir / "measure_next.json").write_text(
        json.dumps(voi_payload, indent=2) + "\n", encoding="utf-8"
    )

    rank_rows = []
    for rk in ranks:
        bid_esc = html.escape(rk.building_id)
        p = rk.top_k_prob
        lo, hi = p.interval if p.interval else (p.value, p.value)
        rank_rows.append(
            f'<tr><td><a href="buildings/{bid_esc}.html">{bid_esc}</a></td>'
            f"<td>{p.value:.3f} ({lo:.3f}–{hi:.3f})</td>"
            f"<td>{rk.rank_interval[0]}–{rk.rank_interval[1]}</td>"
            f"<td>{html.escape(rk.provenance.value)}</td></tr>"
        )

    warn_html = (
        "<ul>" + "".join(f"<li>{html.escape(w)}</li>" for w in warnings) + "</ul>"
        if warnings
        else "<p>No missing-field warnings.</p>"
    )

    voi_rows = "".join(
        f"<tr><td>{html.escape(it.building_id)}</td><td>{html.escape(it.field)}</td>"
        f"<td>{it.expected_impact.value:.4f}</td></tr>"
        for it in voi_items[:15]
    )

    index_html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>School Screening Summary</title><style>{_BASE_CSS}</style></head>
<body>
{banner}
<h1>District Screening Summary</h1>
<p class="note">
  Prioritizes buildings for engineering inspection. Does not evaluate occupancy suitability.
</p>
<h2>Priority Ranking</h2>
<table>
<thead><tr>
  <th>Building</th><th>Top-k Probability (90% CI)</th>
  <th>Rank Interval (5%-95%)</th><th>Provenance</th>
</tr></thead>
<tbody>{"".join(rank_rows)}</tbody>
</table>
<h2>Measure Next (Value of Information)</h2>
<table>
<thead><tr><th>Building</th><th>Field</th><th>Expected Rank Impact</th></tr></thead>
<tbody>{voi_rows}</tbody>
</table>
<h2>Inventory Completeness Warnings</h2>
{warn_html}
</body>
</html>
"""
    (out_dir / "index.html").write_text(index_html, encoding="utf-8")

    risk_map = {r.building_id: r for r in risks}
    for rk in ranks:
        br = risk_map[rk.building_id]
        bid_esc = html.escape(rk.building_id)
        ds_rows = []
        for ds, qty in br.damage_risks.items():
            lo, hi = qty.interval if qty.interval else (qty.value, qty.value)
            ds_rows.append(
                f"<tr><td>{html.escape(ds)}</td><td>{qty.value:.5f}</td>"
                f"<td>{lo:.5f}–{hi:.5f}</td><td>{html.escape(qty.provenance.value)}</td></tr>"
            )
        b_missing = missing_fields.get(rk.building_id, [])
        miss_txt = ", ".join(b_missing) if b_missing else "None"
        b_html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Building {bid_esc}</title><style>{_BASE_CSS}</style></head>
<body>
{banner}
<p><a href="../index.html">&larr; District Summary</a></p>
<h1>Building {bid_esc}</h1>
<p class="note">For engineering inspection prioritization only.</p>
<p>
  <strong>Top-k Probability:</strong> {rk.top_k_prob.value:.3f} |
  <strong>Rank Interval:</strong> {rk.rank_interval[0]}–{rk.rank_interval[1]}
</p>
<p><strong>Missing Fields:</strong> {html.escape(miss_txt)}</p>
<table>
<thead><tr>
  <th>Damage State</th><th>Annual Probability (Mean)</th>
  <th>5%-95% Interval</th><th>Provenance</th>
</tr></thead>
<tbody>{"".join(ds_rows)}</tbody>
</table>
</body>
</html>
"""
        (b_dir / f"{rk.building_id}.html").write_text(b_html, encoding="utf-8")

    return assessments
