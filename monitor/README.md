# Review of reserve ranges across valuation dates

Run the baseline and panel first. From the project root run `python3 monitor/run.py`. Open `runs/monitor/committee.html`. The extension is retrospective and does not change the scored study. The two SVG exhibits and four CSVs rebuild from the verified data and panel. Numeric CSV amounts use USD thousands.

## Design

For each valuation at year-end 1995, 1996 and 1997 use the latest eight accident years. Fit volume-weighted paid Chain Ladder to the upper triangle through age eight. Each insurer contributes 36 visible cells. Compare the remaining payments for seven immature years combined against subsequently observed payments through age eight. This design holds the maximum age constant. Separately reconstruct the original 1997 ten-age study with 55 visible cells and nine immature years.

Use single entities with positive net earned premium throughout each window, strictly positive cumulative paid cells and a finite positive aggregate prediction standard error. Keep negative increments. Require visible premiums only when fitting. Identify the matched panel afterwards as the intersection of all four eligible sets. It conditions on later presence, so show the available samples alongside it. Changing the span changes both the accident years and fitted links. These windows overlap in accident years and payment years. This is a sensitivity study, not independent prospective validation.

Form nominal 95% ranges using the point forecast plus or minus the standard normal 97.5th percentile times the Mack prediction standard error. Normality is an extra assumption. Check the baseline Mack variance against a forward aggregate recursion, including common development factor uncertainty. The last link has one pair and a variance extrapolation. Report signed standardised errors as forecast minus observed divided by the standard error. A positive extreme means the observation is below the lower endpoint.

## Audit trail

* projections.csv contains forecasts and opening balances by insurer and immature accident year. The same aggregate SE appears on each year. Never add it across rows.
* insurers.csv shows the aggregate comparison, signed error split between the two youngest years and the remainder, range position and matched membership.
* windows.csv shows all available and matched results, including the number of positive errors. Below and Above refer to observed payments relative to the interval.
* repetition.csv counts repeated misses within the three eight-age windows only.
* The 1997 results reconcile to the earlier panel by insurer. Removing future amounts and changing future premiums must leave forecasts unchanged. The runner verifies the baseline and panel, the membership intersection, directional counts, split errors and report values. The figures describe the historical study only.

## Decision limits

A predictor can overshoot because of changing loss costs, payment patterns, or both. The comparison does not isolate causes. Do not use observed misses to shrink forecasts or re-centre ranges on the same sample. Validate any revision at a later, unused origin and retain the current estimates as comparators. No incurred tail, capital charge or booked reserve follows from this exercise.
