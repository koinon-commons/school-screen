# Design notes

Choices that a reader of the code might otherwise question, with the reason for each.

- **`scipy.special.ndtr` for the lognormal CDF.** It is vectorised and exact to double precision, which keeps the inner Monte Carlo loop fast.
- **Uniform prior over classes when nothing is known.** When year built, storeys and class are all missing, the three illustrative classes get probability 1/3 each. Missing fields therefore never narrow a rank interval.
- **The hazard adapter is an interface only.** `eqhazard_adapter.get_eqhazard_curve` raises `NotImplementedError`, because writing it without the backend installed would mean guessing its API. See [Limitations](limitations.md).
- **Doc examples are executed.** Code fenced as `python example` in the docs is run from the repository root by `tests/test_docs.py`, so the examples cannot rot silently.
- **Docstring style.** NumPy convention, enforced by ruff rules `D` for `src/`; each docstring states units, the provenance tag and what the uncertainty represents.
- **Commit subjects** use the prefixes `feat:`, `fix:`, `test:`, `docs:`, `refactor:`, `chore:`, `wip:`; a test checks them and rejects attribution trailers.
- **Version labels.** Git tags `v0.1.0-alpha.1`, `v0.1.0-alpha.2`, `v0.1.0`, `v0.1.1` and `v0.1.2` exist; `CHANGELOG.md` has one section per tag and the test suite checks that `pyproject.toml` matches the latest tag.
