# Glossary

**Annual exceedance rate, G(x).** Expected number of times per year that the intensity measure exceeds x at a site, unit 1/year. A hazard curve is G over a range of x.

**Annual probability of a damage state.** \(p_d = 1 - e^{-\lambda_d}\), where \(\lambda_d\) is the annual rate of reaching damage state d. Unit 1/year.

**Aleatory uncertainty.** Variability that more data would not remove, such as record-to-record differences in how a class of building responds. In this package it is the fragility `beta`.

**Assessment.** The `koinon_schema.Assessment` record the package writes for each building: inputs, quantities with intervals, provenance, method name and version, and a content hash.

**Damage state.** A named level of damage (here `DS1_MODERATE` and `DS2_EXTENSIVE`). Fragility curves give the probability of reaching or exceeding one.

**Epistemic uncertainty.** Uncertainty from lack of knowledge, such as an unknown structural class or several candidate hazard curves. It is what the intervals show.

**Fragility curve.** Probability of reaching or exceeding a damage state as a function of intensity, here a lognormal CDF with median \(m\) (g) and log-standard deviation \(\beta\).

**Hazard curve.** Annual exceedance rate of an intensity measure at a site. Several rows of rates are kept as epistemic samples.

**Intensity measure (IM).** The scalar shaking level used by hazard and fragility, in g here.

**Measure-next.** The list of missing inventory fields ordered by expected rank impact.

**Provenance tag.** One of `MEASURED`, `ASSUMED`, `DEFAULT`, `SYNTHETIC`, `ILLUSTRATIVE`. Derived results carry the weakest tag among their inputs.

**Rank interval.** The 5th to 95th percentile of a building's rank across Monte Carlo draws. Rank 1 is highest risk.

**Top-k probability.** Fraction of draws in which a building ranks in the k highest-risk buildings.

**Typology.** The structural class of a building, treated as a probability distribution when not recorded.

**Value of information.** How much a measurement is expected to change the ranking; here the mean change in rank, with an interval over the hypothetical measured values.
