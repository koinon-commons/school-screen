# Needs Sources

The following constants and adapters are currently `ILLUSTRATIVE` placeholders or stubs because no source files were provided in `sources/` and `eqhazard` was not installed at build time:

1. **Structural typology classes and mapping rules (`src/school_screen/typology.py`)**
   - Placeholder classes: `ILL_CLASS_A`, `ILL_CLASS_B`, `ILL_CLASS_C` with illustrative age/storey priors.
   - Replace by placing a typology definition file in `sources/` (e.g., `sources/typology_rules.json`) from a regional building taxonomy.

2. **Fragility curve parameters (`examples/fragility_illustrative.json`, `src/school_screen/fragility.py`)**
   - Placeholder lognormal medians and dispersions (`theta`, `beta`, and parameter uncertainty) for `ILL_CLASS_A`, `ILL_CLASS_B`, `ILL_CLASS_C` across damage states `DS1_MODERATE` and `DS2_EXTENSIVE`.
   - Replace by placing peer-reviewed fragility parameters in `sources/` (e.g., `sources/fragility_curves.json`).

3. **Methods adapter (`src/school_screen/eqhazard_adapter.py`)**
   - `eqhazard` was not installed at build time; `eqhazard_adapter` raises `NotImplementedError`.
   - Install `eqhazard` and implement the `HazardSource` adapter against its public API.
