# Decisions

- Used `scipy.special.ndtr` for lognormal fragility evaluation to keep Monte Carlo sampling fast and exact.
- Assigned uniform prior over illustrative structural classes when `year_built`, `storeys`, and `structural_class` are all missing, ensuring missing fields never narrow rank intervals.
- Implemented `eqhazard_adapter.py` as a stub raising `NotImplementedError` because `eqhazard` was not installed at build time.
