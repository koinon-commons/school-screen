"""Optional methods adapter for eqhazard.

Not written: the package was not installed at build time. The adapter
would return hazard curves with IM in g and rates in 1/yr; its
provenance tag and uncertainty meaning would be defined by that package
and must be read from its public API before the adapter is written.
"""

from __future__ import annotations

from koinon_schema import Building

from school_screen.hazard import HazardCurve


def get_eqhazard_curve(building: Building, seed: int | None = None) -> HazardCurve:
    """Adapter stub for eqhazard (not installed at build time).

    Parameters
    ----------
    building : koinon_schema.Building
        Building whose site the curve would describe.
    seed : int, optional
        Random seed for sampling.

    Returns
    -------
    HazardCurve
        Never returned. A future implementation would give rates in
        1/yr at IM in g, with samples representing epistemic
        uncertainty and a provenance tag set from the source.

    Raises
    ------
    NotImplementedError
        Always.
    """
    raise NotImplementedError("adapter not written: eqhazard was not installed at build time")
