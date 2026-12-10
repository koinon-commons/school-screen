# Changelog

Newest first. Each section corresponds to an annotated git tag.

## [Unreleased]

### Added
- README badge row, install note (side-by-side clone with `koinon-schema`) and repository map.
- `CITATION.cff` and `SECURITY.md`.
- CI workflow (`.github/workflows/ci.yml`) running ruff, pyright, pytest and the licence gate.
- Documentation site: `mkdocs.yml` and a Pages workflow (`.github/workflows/docs.yml`); `mkdocs-material` recorded as CI-only in `docs/DEPENDENCIES.md`.

### Changed
- Nothing. No version change, no behaviour change.

### Fixed
- Nothing.

## [v0.1.1]

### Added
- NumPy-style docstrings on every public module, class, method and function in `src/school_screen/`, stating units, the provenance tag of what is returned and what the uncertainty represents.
- Ruff docstring rules (`D`, numpy convention) enabled for `src/`; tests and scripts are exempt.

### Changed
- `pyproject.toml` version is 0.1.1.
- No behaviour change: docstrings only.

### Fixed
- Nothing.

## [v0.1.0]

### Added
- Acceptance criteria D1 to D4 in `gates.json` with tests in `tests/test_docs.py`: a docs page per module, runnable docs examples, changelog and tag consistency, commit-subject and trailer check.
- Docs: `index.md`, one page per module, `METHODS.md`.
- This changelog; retroactive tags `v0.1.0-alpha.1`, `v0.1.0-alpha.2` and `v0.1.0`.

### Changed
- `scripts/gate.py` gains a docs-criteria check entry (addition only; one-time exception recorded in `docs/DECISIONS.md`).
- Nothing in `src/` changed; behaviour is identical to `v0.1.0-alpha.2`.

### Fixed
- Nothing.

## [v0.1.0-alpha.2]

### Added
- `rank`: top-k probability and 5% to 95% rank intervals.
- `voi`: measure-next prioritisation of missing inventory fields.
- `report` and `cli`: static HTML, `Assessment` JSON records, `school-screen run` command, bundled example inputs.
- Acceptance tests K1 to K8 and `GATE_REPORT.md`.

### Changed
- Nothing.

### Fixed
- Lint line lengths and pyright type narrowing.

## [v0.1.0-alpha.1]

### Added
- Repository scaffold, `gates.json` and `scripts/gate.py`.
- `ingest`: inventory loading that keeps incomplete rows.
- `typology`: structural class inference with `ILLUSTRATIVE` fallback.
- `hazard`: `HazardSource` protocol, file and synthetic sources, `eqhazard` adapter stub.
- `fragility`: lognormal curve registry with illustrative curves.
- `risk`: annual damage-state rate integration and Monte Carlo propagation.

### Changed
- Nothing.

### Fixed
- Nothing.
