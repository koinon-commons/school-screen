# eqhazard_adapter

**Purpose.** Optional methods adapter for the `eqhazard` package (extra `school-screen[eqhazard]`).

**Status.** Stub. `eqhazard` was not installed at build time, so the function raises `NotImplementedError("adapter not written: eqhazard was not installed at build time")`. Listed in `NEEDS_SOURCES.md`. Core code never imports it; the file and synthetic sources are the supported inputs.

**Outputs.** None until written; when written it must return a `HazardCurve` tagged with the provenance of the upstream data.

```python example
from koinon_schema import Building

from school_screen.eqhazard_adapter import get_eqhazard_curve

try:
    get_eqhazard_curve(Building(id="B1"))
except NotImplementedError as exc:
    assert "adapter not written" in str(exc)
else:
    raise AssertionError("expected NotImplementedError")
```
