# Methods

Equations as implemented in `src/school_screen`.

## Fragility (`fragility.py`)

P(DS >= d | IM = x) = Phi( (ln x - ln m) / beta )

Phi is the standard normal CDF (`scipy.special.ndtr`), x the intensity measure in g, m the median (g), beta the log-standard deviation. Values of m and beta in `examples/fragility_illustrative.json` are `ILLUSTRATIVE`; no source file is in `sources/`.

## Annual rate of reaching a damage state (`risk.py`)

lambda_d = sum_i P_mid,i * (G(x_i) - G(x_{i+1})) + P(x_n) * G(x_n)

G(x) is the annual exceedance rate of IM (1/yr), interpolated log-log on a geometric grid of 512 points between the first and last tabulated IM; P_mid,i is the trapezoid mean of the fragility at the grid ends of interval i. Monte Carlo draws hazard curve rows, a structural class from the typology distribution, and median and beta from lognormal perturbations (`median_log_std`, `beta_std`); the reported interval is from the samples.

## Ranking (`rank.py`)

For each joint draw, buildings are ordered by lambda_d. rank interval = 5th to 95th percentile of each building's rank; top-k probability = fraction of draws with rank <= k. For n identical buildings this is k/n.

## Typology (`typology.py`)

Stated class is used as given. Otherwise uniform over three `ILLUSTRATIVE` classes (probability 1/3 each).

## Value of information (`voi.py`)

For each missing field, hypothetical values are substituted and the change in ranking is measured against the baseline; the mean change is the expected impact, with interval over the hypothetical values.
