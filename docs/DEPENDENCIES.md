# Dependencies

- `koinon-schema` (Apache-2.0): Shared data contracts (`Building`, `Assessment`, `Quantity`, `Provenance`).
- `numpy` (BSD-3-Clause): Vectorized Monte Carlo sampling and numerical arrays.
- `scipy` (BSD-3-Clause): Normal CDF (`scipy.stats.norm` / `scipy.special.ndtr`) and numerical quadrature.
- `pydantic` (MIT): Configuration and intermediate record validation.
- `mkdocs-material` (MIT): documentation site theme. CI-only, installed by the docs workflow; not a project dependency.
- `matplotlib`, `pillow` (PSF-style and MIT-CMU): only for regenerating documentation figures; optional dependency group `figures`, not installed by default.
