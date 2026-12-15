"""Generate docs/api.md from the package docstrings (run locally, output is committed)."""

from __future__ import annotations

import importlib
import inspect
from pathlib import Path

MODULES = [
    "ingest",
    "typology",
    "hazard",
    "fragility",
    "risk",
    "rank",
    "voi",
    "report",
    "cli",
    "eqhazard_adapter",
]
OUT = Path(__file__).resolve().parent.parent / "docs" / "api.md"


def main() -> None:
    lines = [
        "# API reference",
        "",
        "Generated from the docstrings by `scripts/make_api_docs.py`. "
        "Every quantity carries a unit, an interval where one exists, and a provenance tag.",
        "",
    ]
    for name in MODULES:
        mod = importlib.import_module(f"school_screen.{name}")
        lines += [f"## `school_screen.{name}`", ""]
        doc = inspect.getdoc(mod)
        if doc:
            lines += [doc.split("\n\n")[0].replace("\n", " "), ""]
        for sym, obj in inspect.getmembers(mod):
            if sym.startswith("_") or getattr(obj, "__module__", None) != mod.__name__:
                continue
            if not (inspect.isfunction(obj) or inspect.isclass(obj)):
                continue
            kind = "class" if inspect.isclass(obj) else "def"
            try:
                sig = str(inspect.signature(obj))
            except (TypeError, ValueError):
                sig = "(...)"
            lines += [f"### `{sym}`", "", "```python", f"{kind} {sym}{sig}", "```", ""]
            d = inspect.getdoc(obj)
            if d:
                lines += ["```text", d, "```", ""]
    OUT.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
