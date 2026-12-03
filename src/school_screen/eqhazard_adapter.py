"""Optional methods adapter for eqhazard."""

from __future__ import annotations

from koinon_schema import Building

from school_screen.hazard import HazardCurve


def get_eqhazard_curve(building: Building, seed: int | None = None) -> HazardCurve:
    """Adapter stub for eqhazard (not installed at build time)."""
    raise NotImplementedError("adapter not written: eqhazard was not installed at build time")
