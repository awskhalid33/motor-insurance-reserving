# Historical valuation protocol · 01

Which paid method better predicts the remaining payments for the two least mature accident years? Assess US private passenger auto liability and medical cover, using nominal net amounts in USD thousands, including allocated expenses. No discount, inflation adjustment or extrapolation beyond the observed development window. This is a retrospective method comparison. It cannot establish the adequacy of a present-day booked reserve.

## Information boundary

The main valuation is 31 December 1997. Repeat as at year-end 1995 and 1996 to assess sensitivity to the valuation date. Keep accident years from 1988 to the valuation year. Age 1 denotes the end of the accident year. Only observations with accident year + age − 1 at or before the cut-off enter selection, diagnostics, prior or development factors. Exclude the field Reserve1997 throughout. Require one observation per visible cell. Structural checks of the complete grid may read keys. Never infer missing payments as zeros.

Single entities only. Require positive net earned premium for every accident year in the visible window. Rank by total net earned premium, counted once per accident year, breaking ties by ascending code. Use the largest as the case study. Pool all other eligible single entities as a separate comparison book before fitting. Check distinct codes, names and single status. Excluding groups reduces double counting but cannot rule out related underwriting, pooling or historical changes. Reselect independently at each date. The historical database is itself a selected sample. This is a simulated information boundary, not a reconstruction of original filing vintages.

## Forecasts

For each book, use all visible matched pairs and volume-weighted paid links. Keep recoveries and negative increments. Stop for negative cumulative paid or a non-positive matched sum. Keep zero cells in the pooled link. Withhold Mack estimates where individual link ratios would divide by zero. For n visible years, project through age n only (8, 9 or 10). Let p[d] be the reciprocal of the product of the links from age d to n, with p[n] = 1.

* Chain ladder (CL) projects remaining payments C[d] × (1 / p[d] − 1). The next increment is C[d] × (f[d] − 1).
* Bornhuetter-Ferguson (BF) uses an expected loss ratio equal to total CL projected age-n paid for the oldest three accident years divided by their total net earned premium. For each year set E = premium × ratio. Remaining payments are E × (1 − p[d]) and the next increment is E × (p[d+1] − p[d]). Vary the prior by relative factors 0.90 and 1.10 as sensitivities only. This internal prior shares the CL pattern and may be stale if pricing changes.
* Reconcile projected paid to current paid plus outstanding through n. Show reported incurred net of bulk and IBNR and implied case outstanding as diagnostics. The residual beyond case is a finite-horizon difference, not pure IBNR.
* Report Mack CL prediction standard errors to age n only, including common factor estimation across years. For the last variance use the minimum of the previous two and the square of the last divided by its predecessor when positive. State the limited support. No BF interval, one-year capital measure or tail implied. Defer the overdispersed Poisson bootstrap pending checks of negative increments and residuals.

## Evaluation fixed before inspecting later amounts

Primary score is the sum of absolute accident-year errors in remaining payments through age 10 for the two youngest years of the 1997 case insurer. Smaller is better on that sample. Ties remain ties. Secondary evidence covers the next calendar year's payments for the same cohorts, all immature accident years, the peer pool and the earlier cut-offs. Report forecast minus observed, absolute error on the total, sum of absolute errors and the largest individual miss. Use the same cells for both methods. Projecting remaining payments and cumulative paid gives identical signed errors when the opening paid is fixed. Exclude the already mature year from scoring. Do not count the overlapping windows as independent evidence or optimise the prior on them.

Save the protocol, inputs, model code and forecast hashes before scoring. The two-stage run must fail on a changed artefact. This local integrity check is not independent time-stamping. Model choice, assumptions and diagnostics are frozen for this run. Any refinements after scoring must be labelled exploratory.

## Pre-scoring implementation note

The first visible-only check found zero at age one for Generali US Branch, accident year 1989, in the 1995 valuation. The original strictly positive cell check would have dropped this comparison. Before any outcome evaluation, the rule above was amended to retain the selected entity, use ratios of sums and suppress its unsupported Mack estimate. No replacement or imputation.
