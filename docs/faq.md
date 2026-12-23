# FAQ

**Is this a safety assessment?** No. It prioritises inspection by an engineer. It never labels a building safe or unsafe, and a test enforces that the source contains no such wording.

**Why are all the numbers marked ILLUSTRATIVE or SYNTHETIC?** No published fragility, typology or hazard source is bundled, and nothing was transcribed from memory. The tags make that visible on every result and every report page. See [Limitations](limitations.md).

**Why does a building with missing data have such a wide rank interval?** Because the data do not separate it from its neighbours. The interval is the honest answer; the [measure-next](tutorial.ipynb) list says which field would narrow it most.

**Can adding data make an interval wider?** Occasionally, by Monte Carlo noise at small sample sizes, but in expectation measuring a field narrows the ranking. The test suite checks that removing a field never narrows an interval.

**What does the top-k probability mean?** The fraction of joint Monte Carlo draws in which the building is among the k highest-risk buildings. For n identical buildings it is k/n.

**Why do results change when I change `--seed`?** The Monte Carlo draws change. With more `--samples` the changes shrink (see the convergence figure in the [gallery](gallery.md)). The same seed always reproduces a run.

**Can I use my own fragility curves?** Yes: pass `--fragility FILE` to the CLI, or `FragilityRegistry.from_json` in Python. See the [how-to guides](howto.md) for the file layout.

**Can I use my own hazard model?** Give the CLI a hazard CSV with `--hazard`, or implement the `HazardSource` protocol. The `eqhazard` adapter is not implemented.

**Does it need internet or a GPU?** No. It runs locally on CPU and makes no network calls.

**Do I need a Phylas account or product?** No.

**How do I cite it?** See `CITATION.cff` in the repository root.
