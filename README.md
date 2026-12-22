# Motor insurance reserving

I compared forecasts of future motor claim payments with subsequent payments across 63 US insurers.

> Independent student study using public Schedule P data. Not affiliated with, commissioned by or reviewed by Hastings Mutual. The reserving committee is hypothetical.

**Aws Khalid** · US private passenger auto liability and medical cover · R and Python

[Committee paper (2 pages)](publications/committee.pdf) · [Technical review (10 pages)](publications/technical.pdf) · [Study protocol](PROTOCOL.md) · [Data sources](DATA.md)

## How much remained to be paid?

At 31 December 1997, paid Chain Ladder (CL) projected **$27.17m** for Hastings Mutual across nine immature accident years through development age ten. Subsequent payments totalled **$22.63m**. The forecast exceeded payments by $4.54m.

The original test compared paid Chain Ladder with Bornhuetter-Ferguson on the two youngest accident years. Their absolute errors totalled $4.16m and $9.07m respectively. I chose paid CL as the benchmark after observing later payments. That choice relied on information unavailable at the end of 1997. The study estimates no tail beyond age ten. The posted reserve exceeds incurred less paid on the full diagonal by $1.437m. Reconcile that gap before considering any release.

## Would the same method win again?

The wider analysis followed scoring. At Hastings, reported development was closer in 1995 and 1996. Paid development was closer in 1997. The windows overlap and end at different ages.

| Hastings valuation | End age | Paid CL | Reported CL proxy | Combined |
|:---|---:|---:|---:|---:|
| 1995 | 8 | $6.24m | $2.92m | $3.51m |
| 1996 | 9 | $6.71m | $3.78m | $5.39m |
| 1997 | 10 | $4.91m | $5.50m | $5.04m |

Each entry sums absolute accident-year errors across immature years. The reported proxy treats projected reported claims as an estimate of end-age paid. The combined approach applies the paid development pattern to the reported estimate.

Across **63 insurers** in 1997, reported CL reduced total absolute error by **25.64%** against paid CL, from $138.26m to $102.82m. It was closer for 46 insurers. The ranking survived removal of the five largest by premium. A prospective test should examine settlement timing and case reserving practices.

![1997 total absolute accident-year error across 63 insurers in USD millions. Paid CL 138.26 and reported CL proxy 102.82.](publications/errors.svg)

Only 45 of 59 insurer totals fell within approximate 95% Mack ranges. Four insurers lacked supported standard errors. The Hastings calendar diagnostic also flagged possible dependence. Review these assumptions before relying on the $2.49m prediction standard error.

## Explore the evidence

| Question | Implementation and evidence |
|:---|:---|
| How were later payments masked? | [Inputs](R/input.R) · [Tests](tests/test.R) · [Protocol](PROTOCOL.md) |
| How were the initial estimates scored? | [Forecasts](R/forecast.R) · [Scoring](R/score.R) · [Reference results](reference/summary.csv) |
| How sensitive are estimates to payment timing? | [Diagnostics and 10,000 simulations](supplement/README.md) · [Cash flow scenarios](panel/README.md) |
| Did the ranges hold across dates? | [Matched insurer analysis](monitor/README.md) |
| How did the alternative methods perform? | [Reported claims, Cape Cod and reserve reconciliation](comparison/README.md) |
| What was separately recalculated? | [Paid models](audit/check.py) · [Five methods and diagnostics](comparison/verify.py) |
| Where are the printable reports? | [Publications and checksums](publications/README.md) |

## Reproduce the study

Use Python 3.9+ and R 4.2+ with Rscript available. No additional packages are needed. From the repository root run

```sh
python3 rebuild.py
```

The command works in a temporary copy, runs the tests, fits and scores the baseline, rebuilds all extensions and checks the publications. Existing results remain untouched. It uses the verified local CAS file if present or downloads the pinned file into the temporary copy. For offline use follow [DATA.md](DATA.md).

Run `python3 rebuild.py --committed` to check a fresh local clone of HEAD. Uncommitted edits are excluded. GitHub Actions runs the working-copy check on a fresh checkout. The [workflow](.github/workflows/reserving.yml) uses read-only repository permissions.

Five baseline CSVs are compared with the original reference using absolute tolerance 1e-7 or relative tolerance 1e-10 for numeric values. The audit keeps labels, membership counts and wins exact. Both HTML reports must reproduce byte for byte. The stored PDFs undergo checksum verification. PDF rendering depends on fonts and software versions.

The original protocol and results share a commit. The forecast freeze establishes local integrity without independent pre-registration. The panel, diagnostics, simulations and alternative methods are retrospective. These historical results cannot determine a present-day booked reserve.

## Licence

The [MIT licence](LICENSE) covers my original work. The underlying CAS Schedule P data are excluded. See [data sources and terms](DATA.md).
