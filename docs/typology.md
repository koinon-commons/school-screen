# typology

**Purpose.** Infer a probability distribution over structural classes for one building.

**Inputs.** A `Building`; optionally a `sources_dir` containing `typology_rules.json`.

**Outputs.** `TypologyResult(probabilities, provenance)`. If the building states its class, that distribution is returned with its recorded provenance. If `sources/typology_rules.json` is absent, a uniform distribution over the three classes `ILL_CLASS_A/B/C` is returned, tagged `ILLUSTRATIVE`. The probabilities themselves are the uncertainty representation.

```python example
from koinon_schema import Building

from school_screen.typology import infer_typology

t = infer_typology(Building(id="B1"))
assert abs(sum(t.probabilities.values()) - 1.0) < 1e-9
assert t.provenance.value == "ILLUSTRATIVE"
```
