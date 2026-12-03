# school-screen

`school-screen` ranks a portfolio of school buildings by seismic damage risk with explicit uncertainty so owners can decide where to send an engineer first. It produces per-building static HTML reports, a district summary, `Assessment` JSON records, and a prioritized "measure next" list for missing inventory fields.

**What it does not do:** It does not perform engineering inspections, certify structural adequacy, or issue any occupancy or safety verdict.

## Quickstart

```bash
uv sync
uv run school-screen run examples/inventory.csv --hazard examples/hazard.csv --out out/
```

## Provenance Tags

Every quantity and assessment carries one of five provenance tags:
- `MEASURED`
- `ASSUMED`
- `DEFAULT`
- `SYNTHETIC`
- `ILLUSTRATIVE`

When any `SYNTHETIC` or `ILLUSTRATIVE` input is used (including the bundled illustrative typology and fragility curves), every generated HTML page displays a prominent warning banner.

## Independence

Nothing in this repository requires a Phylas product, Phylas account, or Phylas data. All screening runs locally and offline.
