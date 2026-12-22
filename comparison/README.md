# Comparing paid and reported development

This extension followed scoring. The historical protocol defined the original comparison. The protocol and results first appeared in the same commit. The saved checksums establish local consistency, without external pre-registration. These additional results cannot serve as a fresh test.

Run `python3 comparison/run.py` at the repository root after running `python3 audit/check.py`. Base R and standard Python suffice. The eight outputs stay in runs/comparison. A repeat compares numeric cells at absolute tolerance 1e-7 or relative tolerance 1e-10, and text exactly. Source amounts are USD thousands. Monetary columns in summary.csv and columns ending in USDm are USD millions. Wins compare absolute errors against paid CL within each insurer. Net means forecast less paid.

## Decision record

1. Keep the original Hastings Mutual target. For 1996 and 1997 together, paid Chain Ladder (CL) missed by $4.16m and the original Bornhuetter-Ferguson (BF) by $9.07m. Reported CL missed by $4.70m and Cape Cod by $5.02m. The selected benchmark for this historical case remains paid CL.
2. For the nine immature years combined, use $27.17m as a retrospective, undiscounted paid benchmark through age ten. Observed subsequent payments were $22.63m. No amount beyond ten is included. The tail is unestimated. A full booking decision requires a tail study, latest claims information and reconciliation of the booked basis.
3. Investigate reported development first for the wider panel. It produced smaller absolute errors for 46 of 63 insurers across nine years and 42 of 63 across the youngest two. Review case reserve policies, closing rates and recoveries before relying on those factors. Test again on unused data.
4. Keep the Mack standard error as a conditional diagnostic. Withhold reliance on the nominal range. Neither the point comparison nor the calendar statistic establishes a cause.

## Panel results

Sum of absolute accident-year errors for the nine immature years at year-end 1997, USD millions. Signed totals allow offsets across years and insurers.

| Method | Absolute | Signed | Hastings absolute | Hastings forecast |
|:---|---:|---:|---:|---:|
| Paid CL | 138.26 | 69.04 | 4.91 | 27.17 |
| Original BF | 179.12 | 111.84 | 10.48 | 32.78 |
| Cape Cod | 135.51 | 74.20 | 5.73 | 28.02 |
| Reported CL proxy | 102.82 | 10.43 | 5.50 | 27.68 |
| Reported estimate with paid pattern | 113.00 | 43.63 | 5.04 | 27.30 |

Each year-end uses accident years from 1988, so endpoints advance from ages eight to ten. Reselect single entities with positive premium in every visible year. Exclude negative cumulative paid or non-positive matched sums. Retain signed movements. With 65 usable insurers at each earlier date, paid versus reported errors were $104.07m versus $93.00m in 1995 and $117.63m versus $100.52m in 1996. Samples, maturity and horizons change. The comparisons overlap.

Each fit uses only visible amounts and is repeated with later monetary fields blanked. A separate diagnostic reads the posted field after all forecasts. Tests reconcile the original 1997 methods against 252 scores, including both cohort definitions. The checks do not re-estimate the stochastic simulations.

## Matching the endpoint

Reported equals cumulative incurred less bulk and IBNR. Develop that series with volume-weighted links, then subtract opening paid. This proxy assumes the projected end-age reported amount can stand in for cumulative paid. The reported estimate itself can still include case outstanding. The 1997 panel had $7.543m of aggregate case outstanding at the observed endpoints. No realised case balance enters a forecast.

As a separate sensitivity, multiply projected end-age reported amounts by the unpaid share from the paid pattern. This combines two assumptions about development. No negative amounts are clipped. Another sensitivity changes the outcome to reported at the endpoint less opening paid for both forecasts. It tests a different question. In sensitivity.csv the minimum gap is paid absolute error less reported absolute error after the most adverse single omission.

Code 11231 has a negative reported cell. Excluding this entire insurer gives $127.13m paid versus $96.13m reported. Removing the five largest by total premium gives $102.91m versus $75.78m. Both checks retain the ranking. No adjustment to the actual underlying case balances is inferred.

## BF prior and diagnostics

Cape Cod divides total paid by the sum of premiums weighted by estimated paid shares, including the oldest year. Apply this common ratio to each year's premium times its estimated unpaid share. At Hastings this changes the ratio from 89.28% to 76.32%. The panel fits a distinct prior per entity. The result concerns the prior choice, not a general ranking of BF against CL.

For Hastings, compare each individual paid link with the median at its age, ignoring equal values. Within each calendar diagonal count the smaller of the high and low counts. Sum those minima. Under the approximate binomial calculation the mean is 13.25 and variance 3.9082. The observed 8 falls below the approximate 95% limits of 9.38 and 17.12. The statistic flags possible calendar structure.

For adjacent development ages, rank the shared accident years separately within each age and weight each Spearman correlation by the number of pairs less one. The weights sum to 28. Under the null, the approximate standard error is 1/√28. The statistic of −0.186 falls outside the central 50% range (±0.127) proposed by [Mack, Appendix G](https://www.actuaries.org.uk/system/files/documents/pdf/crm2-D6.pdf#page=44) but inside the central 95% range (±0.370). These use normal quantiles at 0.75 and 0.975 respectively. The narrower screen prompts investigation. Even under the null it flags about half of cases. The result does not reject zero correlation at the 5% level. Small samples limit both checks. The $2.49m Mack prediction standard error assumes independence across accident years and common age-specific development and variance patterns.

## Book reconciliation

The 1997 diagonal shows $145.766m incurred less $115.825m paid, leaving $29.941m. Removing the $0.030m on 1988 gives $29.911m for the nine immature years. Reserve1997 is a repeated entity-level posted amount of $31.378m. The difference of $1.437m from the full diagonal remains unallocated. No part of it is assigned to prior years or tail without further evidence. None of these differences is a proposed release.

## Context

Meyers and Shi examine retrospective testing on Schedule P. Leong, Wang and Chen report underestimated reserve risk in their ODP bootstrap backtest. This study uses different selection rules and a scaled Poisson simulation. The results are related evidence, not a replication. UK TAS 100 and TAS 200 are useful references for documenting assumptions, uncertainty and communication. This educational US historical study makes no assertion of compliance or formal applicability.

- [Meyers and Shi, retrospective testing](https://actuaries.org/app/uploads/2025/07/Meyers_Shi_Paper_Madrid2011.pdf)
- [Leong, Wang and Chen, Variance 8(2)](https://variancejournal.org/article/120827.pdf)
- [Calendar test and Mack references](https://search.r-project.org/CRAN/refmans/ChainLadder/html/cyEffTest.html)
- [Source field definitions](https://cran.r-project.org/web/packages/raw/raw.pdf)
- [FRC TAS 100](https://www.frc.org.uk/library/standards-codes-policy/actuarial/tas-100/) and [TAS 200](https://www.frc.org.uk/library/standards-codes-policy/actuarial/tas-200/)

## Verification and correction

The first local implementation of ExcludeTop5 ranked Hastings alone. It retained 62 insurers. The corrected version ranks all 63 fitted entities by total net earned premium over 1988–97, counting each accident year once, before splitting into cohorts. Membership is recorded in membership.csv in descending order, with ties broken by ascending code. The five exclusions are 14176, 11231, 18163, 33499 and 13889. For the two youngest years, reported development wins for 39 of the remaining 58 insurers. Aggregate errors are $47.49m for reported and $66.14m for paid. These 58 insurers are selected differently from the monitoring sample.

Run `python3 comparison/verify.py` to check the saved tables separately. R decodes the source. Python reconstructs the visible triangles, factors, five forecasts, subsequent payments, scores, sensitivity results, diagnostic statistics and posted balance reconciliation. Numeric comparisons allow absolute differences up to 1e-6 or relative differences up to 1e-10. The checks concern arithmetic under the chosen assumptions.
