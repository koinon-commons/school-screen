# school-screen

**Rank school buildings by earthquake risk, with uncertainty on every result, so an engineer goes to the right place first.**

<p align="center">
  <img src="_static/img/uncertainty_collapse.gif" alt="SYNTHETIC: rank intervals narrowing as structural class is measured for more buildings" width="720">
</p>

<p align="center"><em>SYNTHETIC district, ILLUSTRATIVE fragility. Rank uncertainty narrows as structural class is measured for more buildings.</em></p>

`school-screen` is a local, offline tool. From a building inventory, a hazard curve file and fragility curves it computes the annual probability of reaching a damage state by seeded Monte Carlo, ranks the portfolio, and reports each rank as an interval and a top-k probability, never as a bare score. It also lists which missing inventory fields are most worth measuring.

!!! warning "What this is not"
    It prioritises inspection. It does not perform engineering inspections, certify structural adequacy, or issue any occupancy or safety verdict about a building. The bundled typology and fragility curves are `ILLUSTRATIVE` and every bundled-example report carries a banner saying so. It needs no Phylas product, account or data.

## Where to start

| I want to | Go to |
|---|---|
| Follow the pipeline step by step with real output | [Tutorial](tutorial.ipynb) |
| See what the output looks like | [Gallery](gallery.md) |
| Do a specific task | [How-to guides](howto.md) |
| See how the code is organised | [Architecture](architecture.md) |
| Understand the method and equations | [Theory](theory.md) and [METHODS](METHODS.md) |
| Run it on an inventory | [Worked examples](examples.md) |
| Look up a function | [API reference](api.md) and the module pages below |
| Check what is verified and what is not | [Status](status.md) and [Limitations](limitations.md) |
| Look up a term or a common question | [Glossary](glossary.md) and [FAQ](faq.md) |

## Pipeline

```text
inventory.csv --> ingest --> typology --> risk (Monte Carlo) --> rank --> voi --> report
                               ^               ^
                         class probabilities   hazard curve samples + fragility curves
```

## Provenance tags

Every quantity carries one of `MEASURED`, `ASSUMED`, `DEFAULT`, `SYNTHETIC`, `ILLUSTRATIVE`. Any `SYNTHETIC` or `ILLUSTRATIVE` input makes every derived result carry that tag, and every generated HTML page shows a banner.

## Module pages

[ingest](ingest.md), [typology](typology.md), [hazard](hazard.md), [fragility](fragility.md), [risk](risk.md), [rank](rank.md), [voi](voi.md), [report](report.md), [cli](cli.md), [eqhazard_adapter](eqhazard_adapter.md). Also [METHODS](METHODS.md), [Design notes](design-notes.md), [DEPENDENCIES](DEPENDENCIES.md), [NEEDS_SOURCES](NEEDS_SOURCES.md).
