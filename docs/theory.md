# Theory

The method is a standard fragility-and-hazard convolution with Monte Carlo propagation of epistemic uncertainty. This page gives the equations as implemented in `src/school_screen`; [METHODS](METHODS.md) lists them per module. All numeric parameter values in the repository are `ILLUSTRATIVE` or `SYNTHETIC`.

## Fragility

The probability that a building of structural class \(c\) reaches or exceeds damage state \(d\) at intensity \(x\) (in g) is a lognormal CDF:

\[
P(DS \ge d \mid IM = x) = \Phi\!\left(\frac{\ln x - \ln m_{c,d}}{\beta_{c,d}}\right)
\]

where \(\Phi\) is the standard normal CDF, \(m\) the median in g and \(\beta\) the logarithmic standard deviation. The lognormal form is the usual convention in seismic fragility work (see Kennedy and Ravindra, 1984; Porter, 2015).

## Annual rate of damage

With \(G(x)\) the annual exceedance rate of intensity (1/yr) from the hazard curve, the annual rate of reaching damage state \(d\) is

\[
\lambda_d = \int_0^\infty P(DS \ge d \mid IM = x)\,\left|\frac{dG}{dx}\right|\,dx
\approx \sum_i \bar P_i\,\bigl(G(x_i) - G(x_{i+1})\bigr) + P(x_n)\,G(x_n)
\]

evaluated on a 512-point geometric grid, with \(G\) interpolated log-log. The annual probability is \(p_d = 1 - e^{-\lambda_d}\), carried with the unit label 1/year.

## Propagating uncertainty

For each building and each draw \(s = 1,\dots,S\), the package samples

1. a structural class from the typology distribution (classification uncertainty),
2. a hazard curve row (epistemic hazard uncertainty),
3. a fragility median \(m = m_0 e^{\sigma_m z_1}\) and \(\beta = \max(0.05, \beta_0 + \sigma_\beta z_2)\) with \(z_1, z_2 \sim N(0,1)\).

The reported mean, standard deviation and 5-95% interval are taken over the draws. The interval is epistemic spread; it is not a confidence interval on observed damage. The seed is part of the output.

## Ranking

For draw \(s\), buildings are ordered by \(p_d^{(s)}\), with random tie-breaking, giving rank \(r_i^{(s)}\) (1 is highest risk). Then

\[
\Pr(\text{top-}k)_i = \frac{1}{S}\sum_s \mathbf 1\!\left[r_i^{(s)} \le k\right],\qquad
\text{rank interval}_i = \bigl[q_{0.05}(r_i),\, q_{0.95}(r_i)\bigr].
\]

The top-k probability carries a normal-approximation 90% interval, \(\hat p \pm 1.645\sqrt{\hat p(1-\hat p)/S}\), clamped to [0, 1], which reflects Monte Carlo sampling error only. For \(n\) identical buildings every top-k probability is \(k/n\).

## Value of information

For each missing field of each building, hypothetical values are substituted (for structural class, each class weighted by its current probability), the risk is recomputed, and the change in the building's ranking relative to the baseline is measured. The probability-weighted mean is the expected rank impact (dimensionless), with an interval over the hypothetical values. This identifies which measurement would narrow the ranking most; it is a prioritisation aid, not a measure of building condition.

## A closed-form check

For a power-law hazard curve \(G(x) = k_0 x^{-k}\) and a lognormal fragility with median \(m\) and log-standard deviation \(\beta\), the annual rate integral has the closed form (Cornell et al., 2002)

\[
\lambda_d = G(m)\,\exp\!\left(\tfrac12 k^2 \beta^2\right).
\]

The numerical integral in `risk.integrate_annual_rate` is tested against high-resolution quadrature of the same integrand (criterion K1, `tests/test_acceptance.py`). The closed form is a useful sanity check on a hand calculation: it shows that the rate rises with the hazard slope \(k\) and with the fragility dispersion \(\beta\), which is why the aleatory spread of the fragility curve cannot be ignored. The package does not use the closed form, because real hazard curves are tabulated and not power laws.

## Why intervals and not scores

Two buildings with the same mean annual probability can have very different rank intervals when one has a recorded structural class and the other does not. A bare score hides this. The package carries the whole joint sample through ranking so that the rank interval and top-k probability reflect every source of uncertainty together, and the value-of-information step then says which missing field would shrink the interval most.

## What the numbers mean

The outputs support one decision: where to send an engineer first. They say nothing about whether any building is safe or unsafe to occupy, and they are only as good as their inputs, which here are synthetic or illustrative.

## References

- Kennedy, R. P. and Ravindra, M. K. (1984). Seismic fragilities for nuclear power plant risk studies. *Nuclear Engineering and Design* 79(1), 47-68.
- Cornell, C. A., Jalayer, F., Hamburger, R. O. and Foutch, D. A. (2002). Probabilistic basis for 2000 SAC Federal Emergency Management Agency steel moment frame guidelines. *Journal of Structural Engineering* 128(4), 526-533.
- Porter, K. (2015). A beginner's guide to fragility, vulnerability, and risk. In *Encyclopedia of Earthquake Engineering*, Springer, Berlin, Heidelberg. doi:10.1007/978-3-642-36197-5_256-1.

Each reference was checked against its Crossref record (title, authors, year, journal, volume, pages, DOI) on 2026-12-22. Cornell et al. is doi:10.1061/(ASCE)0733-9445(2002)128:4(526) and Kennedy and Ravindra is doi:10.1016/0029-5493(84)90188-2.
