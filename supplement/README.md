# Payment patterns and reserve uncertainty

This exploratory supplement followed scoring. The original selection, estimates and decision rule remain unchanged. All CSV amounts are in USD thousands. Run from the project root with Python 3 and R using the standard libraries.

    python3 supplement/run.py

The script checks the existing baseline and rebuilds the supplement in temporary storage before writing runs/diagnostics. It checks the prior output on repeat runs. For replication on another computer first create the baseline using python3 run.py all. No data download is required if the verified baseline is available.

## Diagnostics

For all six valuation and book combinations, stability.csv deletes one matched accident year at a time within each link. The last link has only one pair. stress.csv uses up to the most recent three or five pairs per link. Younger accident years contribute to more of the early links. The windows overlap. These checks cannot identify an optimal window.

bridge.csv decomposes the error through the last common age. Let C be paid so far, p the modelled fraction paid, A the amount observed by the end age and E the prior expected end-age amount. The Chain Ladder error equals (C − pA) / p. BF adds (1 − p)(E − C / p). This is an accounting identity. The first term can reflect both settlement patterns and later changes in loss amounts. It does not identify a causal effect.

## Signed payments

The only negative increment on the 1997 case triangle occurs at age nine for accident year 1989. The baseline retains it. In adjustment.csv the timing scenario replaces the age eight and nine increments of 6 and −1 with 5 and 0. The zero-only scenario leaves 6 unchanged and raises total paid by one. Neither is a claim about the underlying transaction.

## Simulation design and limitations

Use the timing scenario only. Fit a quasi-Poisson log-link model with accident year and development age main effects to 55 visible increments. Confirm that the 45 fitted future means sum to the adjusted Chain Ladder estimate by year. The Pearson dispersion uses 36 residual degrees of freedom. residuals.csv divides Pearson residuals by the square root of dispersion times one minus leverage, with the full product under the root. Unit-leverage cells have no adjusted residual. calendar.csv sums fitted and observed payments by calendar year. Large deviations may reflect mix or timing and the diagonals have unequal support.

For each of 10,000 draws, generate independent pseudo-history cells as dispersion times Poisson(mean / dispersion). Refit volume-weighted links and project from the simulated diagonal. Simulate future process payments by accident year using the same scaled Poisson law conditional on those projections. This is a parametric bootstrap of the fitted incremental model with refitted pseudo-histories. It uses a stronger distributional assumption than quasi-likelihood. The scale is fixed. The model excludes negative future movements, common calendar shocks and development after age ten. Small fitted means can produce many simulated zeros. The empirical range describes a model sensitivity. It is neither a validated coverage guarantee nor a one-year capital estimate.

simulation.csv reports the mean, standard deviation, Monte Carlo standard error of the mean, central percentiles and percentage of draws strictly below the observation. Outcomes are used only for comparison. One realised history cannot validate the percentile levels. Assess the variation in dispersion and calendar patterns before relying on a common scale. The seed is 19971231. The published forecast freeze does not cover this supplement.
