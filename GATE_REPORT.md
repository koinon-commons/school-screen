# Gate Report: school-screen

| ID | Status | Description |
| --- | --- | --- |
| ruff-check | PASS | Ruff lint check |
| ruff-format | PASS | Ruff format check |
| pyright | PASS | Pyright basic type check |
| pytest | PASS | Full test suite (25 passed) |
| license-gate | PASS | Permissive license check |
| K1 | PASS | for a single building with a point-value hazard curve and a fixed fragility curve, risk matches a closed-form or high-resolution quadrature answer you derive in the test, within a stated tolerance. |
| K2 | PASS | Monte Carlo results are identical for the same seed and converge as the sample count grows (test the trend, not one number). |
| K3 | PASS | with all buildings identical, every building's top-k probability is k/n within sampling error. |
| K4 | PASS | removing a field from one building widens that building's rank interval or leaves it unchanged. It never narrows it. |
| K5 | PASS | voi ranks a field that fully determines class above a field with no effect, on a constructed case. |
| K6 | PASS | the quickstart runs on the bundled example inventory offline and writes valid Assessment records. |
| K7 | PASS | a run that uses any ILLUSTRATIVE curve shows the banner on every report page. |
| K8 | PASS | the forbidden-phrase test from hard rule 7 passes. |
| D1 | PASS | every module under src/ has a docs/ page. |
| D2 | PASS | every code block marked as an example in docs/ runs. |
| D3 | PASS | CHANGELOG.md has a section for every tag and the pyproject.toml version matches the latest tag. |
| D4 | PASS | no commit subject lacks an allowed prefix or contains an attribution trailer. |

## Illustrative or Stubbed Items
- `typology.py`: Uses three illustrative structural classes (`ILL_CLASS_A`, `ILL_CLASS_B`, `ILL_CLASS_C`) tagged `ILLUSTRATIVE` when `sources/typology_rules.json` is absent.
- `examples/fragility_illustrative.json`: Uses illustrative lognormal fragility parameters tagged `ILLUSTRATIVE`.
- `eqhazard_adapter.py`: Stub raising `NotImplementedError("adapter not written: eqhazard was not installed at build time")`.

## Notes / Open Questions
- Catch-up (v0.1.0): D1 to D4 added after the original gate; 12 of 12 criteria pass. History was not rewritten; commits before f40d4db lack prefixes and e44d521 is exempted in D4 (docs/DECISIONS.md).
- Ruff docstring rules are not yet enabled (spec 2B item 9).
- Nothing here is validated on measured data: all hazard, typology and fragility inputs bundled are ILLUSTRATIVE or ASSUMED.
