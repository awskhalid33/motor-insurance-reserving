# Motor insurance reserving

**Aws Khalid** · US private passenger auto liability · Historical research · December 2026

How well could an actuary have predicted the payments still to come on the least mature accident years?

At year-end 1997, paid Chain Ladder projected $23.03m for the two youngest years at Hastings Mutual through age ten. Bornhuetter-Ferguson projected $27.93m. The subsequent payments were $18.86m. Chain Ladder gave the closer estimate but overstated payments on both cohorts. This supports investigating settlement speed and the prior loss ratio before using either approach.

[Valuation protocol](PROTOCOL.md) · [Source and checks](DATA.md) · [Reference results](reference/summary.csv) · [Research note](reference/review.html)

## Reproduce locally

Use Python 3.9 or later and R 4.2 or later with Rscript on PATH. No external Python or R packages are required. The first run downloads a verified 59 KB CAS data object. Keep the generated data and runs local. The installer already executes the following steps for the baseline.

```sh
python3 run.py fit
python3 run.py score
python3 review.py
```

Run tests without any download using `python3 run.py test`. To repeat in a fresh directory, use `python3 run.py all --name replication` and `python3 review.py replication`. To recheck the original baseline, use `python3 run.py verify`. Existing runs are never replaced. For an offline run, place the pinned file at data/raw/ppauto.rda as described in DATA.md.

## How to read the output

Open runs/baseline/review.html locally. The report describes this specific study. For a different portfolio or method, revise the interpretation and use a separate study version. All monetary CSV columns are in USD thousands.

| File in the run | Contents |
|---|---|
| members.csv | Selected insurer and peer codes at each cut-off |
| triangles.csv | Observed cells only. Missing cells are blank in economic terms and encoded as NA |
| pattern.csv | Matched volumes, link ratios, pair counts and Mack variances |
| diagnostics.csv | Prior, recoveries, entity counts and aggregate prediction errors |
| forecast.csv | CL, BF and relative prior stresses. NextPaid is a payment forecast and Remaining is the finite-horizon outstanding estimate |
| freeze.json | Local SHA-256 checksums recorded before scoring |
| by_year.csv | Errors and observed payments for each immature accident year |
| summary.csv | Signed and absolute results by portfolio, horizon and cohort |
| scores.json | Hashes binding the two score tables to the forecast record |

Next means the following calendar year. ToAge means through age 8, 9 or 10 for valuations in 1995, 1996 or 1997 respectively. Youngest2 means the two latest accident years. Only CL and BF enter the main comparison. BF_low and BF_high test the prior at 90% and 110% of baseline.

## Controls and limits

The build uses only base R and the Python standard library. The first reference run used R 4.5.0 on Linux. The 30 offline checks cover input integrity, premium reconciliation, known forecasts, ties, zeros and scoring. Three further checks erase future fields before refitting. The separate Python implementation checks forecasts, scores and aggregate Mack errors using an alternative recursion. Output rounding may vary by platform.

Reference results come from the initial scored run. Their local checksum record does not certify an independently witnessed registration. Historical sensitivity windows overlap. The 1995 selection differs from 1996 and 1997. There is no tail beyond the stated age. Examine payment speed, prior stability and the negative payment before considering a bootstrap or a committee recommendation. No production, capital or regulatory use is implied.
