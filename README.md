# school-screen

[![CI](https://github.com/koinon-commons/school-screen/actions/workflows/ci.yml/badge.svg)](https://github.com/koinon-commons/school-screen/actions/workflows/ci.yml)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue)
![Licence: Apache-2.0](https://img.shields.io/badge/licence-Apache--2.0-green)
![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-orange)
![Status: alpha](https://img.shields.io/badge/status-alpha-yellow)

`school-screen` ranks a portfolio of school buildings by seismic damage risk with explicit uncertainty so owners can decide where to send an engineer first. It produces per-building static HTML reports, a district summary, `Assessment` JSON records, and a prioritized "measure next" list for missing inventory fields.

**What it does not do:** It does not perform engineering inspections, certify structural adequacy, or issue any occupancy or safety verdict.

## Quickstart

```bash
uv sync
uv run school-screen run examples/inventory.csv --hazard examples/hazard.csv --out out/
```

### Install

`school-screen` depends on `koinon-schema` through a local path dependency (`../koinon-schema`), so clone the two repositories side by side:

```text
koinon/
  koinon-schema/
  school-screen/
```

```bash
git clone https://github.com/koinon-commons/koinon-schema
git clone https://github.com/koinon-commons/school-screen
cd school-screen
uv sync
```

The quickstart above runs from inside `school-screen/`.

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

## Repository map

| Path | Contents |
|---|---|
| `src/school_screen/` | Package: ingest, typology, hazard, fragility, risk, rank, voi, report, cli, eqhazard adapter |
| `tests/` | Test suite, including the no-verdict phrase check and docs checks |
| `docs/` | Documentation site source (module pages, METHODS, DECISIONS, DEPENDENCIES, NEEDS_SOURCES) |
| `examples/` | Example inventory and hazard CSV files, all illustrative |
| `sources/` | Place for user-supplied source files; constants are only transcribed from here |
| `scripts/` | `gate.py` acceptance gate and `license_gate.py` licence check |
| `gates.json` | Acceptance criteria run by the gate |
