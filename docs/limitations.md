# Limitations and honesty

This page lists what the package does not do and where its outputs should not be trusted.

## It is not an engineering assessment

`school-screen` ranks buildings for inspection. It does not inspect, certify, or say whether any building is safe or unsafe to occupy. A low rank is not evidence of adequacy, and a high rank is not evidence of a defect.

## No real source data is bundled

| Input | State |
|---|---|
| Structural classes `ILL_CLASS_A/B/C` | Invented placeholders, tagged `ILLUSTRATIVE` |
| Typology weights (year, storeys to class) | Invented heuristic weights, tagged `ILLUSTRATIVE` |
| Fragility medians and betas | Invented placeholders in `examples/fragility_illustrative.json`, not from any standard or paper |
| Example hazard curve (`examples/hazard.csv`) | Invented numbers tagged `ASSUMED` by the file reader; not from a hazard model |
| Example inventory | Five invented schools; the figures use 16 invented buildings |

Real public structure and fragility data were considered and not bundled. The candidate sources found (the Hazus earthquake technical manual tables) are published as tables inside the FEMA Hazus Earthquake Model Technical Manual 6.1 PDF (https://www.fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-6-1.pdf, searched 2026-12-23), with no separate parameter download and no licence statement that could be confirmed, and using them would also need a mapping from their building taxonomy to this package's typology, which is a modelling decision and not a data download. Constants are only transcribed from files placed in `sources/`, so nothing was typed in from memory.

Every figure and table in this documentation therefore shows how the machinery behaves, not what any real district looks like. The real-world accuracy of the method has not been validated against observed damage.

## Known gaps in the code

- **Hazard adapter.** `eqhazard_adapter` is a stub that raises `NotImplementedError`.
- **Typology rules file.** `infer_typology` accepts a `sources_dir` containing `typology_rules.json`, but only its `default` distribution is read, and `school-screen run` does not pass a `sources_dir`, so the CLI always uses the illustrative rules. Use the Python API to supply your own.
- **One intensity measure.** Hazard and fragility are both in g (a single scalar intensity per building site). Spectral shape, soil amplification and site effects are not modelled.
- **Independent buildings.** Each building is simulated separately with its own hazard row draw. Spatial correlation of ground motion between nearby schools is not modelled, so joint rank probabilities are approximate for a real district where shaking is correlated.
- **Damage states only.** The output is the annual probability of reaching a damage state. There is no loss, casualty or downtime model.
- **Aleatory and epistemic mixed.** The fragility `beta` is aleatory and is inside the integral; epistemic spread comes from the class, hazard rows and the parameter standard deviations. The interval is not a confidence interval on observed damage.
- **Monte Carlo error.** With few draws, intervals and top-k probabilities carry sampling error (see the convergence figure in the [gallery](gallery.md)). The top-k probability reports a normal-approximation interval for this error.
- **Alpha status.** The API may change between releases.

## What would change this page

Real typology rules, published fragility parameters and a real hazard backend would let the placeholders be replaced. See [NEEDS_SOURCES](NEEDS_SOURCES.md). Constants are only transcribed from files placed in `sources/`, never typed in from memory.
