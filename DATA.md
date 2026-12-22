# Source and reconciliation

The main file is [ppauto.rda](https://raw.githubusercontent.com/casact/raw_package/e7a5f924ec4ec44145f4db989ac10d792ac5a02a/data/ppauto.rda) from the Casualty Actuarial Society’s R Actuarial Workshops repository, revision e7a5f924ec4ec44145f4db989ac10d792ac5a02a. The [import script](https://github.com/casact/raw_package/blob/e7a5f924ec4ec44145f4db989ac10d792ac5a02a/data-raw/CAS_reserves.R) maps ppauto_pos.csv into the R object. Schedule P losses are historical US private passenger auto liability/medical experience. [Reference manual](https://cran.r-project.org/web/packages/raw/refman/raw.html) and [package description](https://github.com/casact/raw_package/blob/e7a5f924ec4ec44145f4db989ac10d792ac5a02a/DESCRIPTION).

The package specifies MPL-2.0 or its licence file. We make no separate licence claim for the underlying filings. This project retrieves the object locally and excludes it from version control. Confirm permissions separately before redistributing raw data. The CRAN GitHub mirror is a fallback, subject to the same SHA-256. The object is 59,212 bytes.

    1a5ce233d0f587ae35bb596e31dfdb5f183b8705885f7b07dd06f74aa38eee45

The two copies matched on 22 December 2026. During initial verification, the twelve retained columns matched all 14,600 rows of the private passenger extract in [kasaai/insurance](https://github.com/kasaai/insurance/blob/master/data-raw/schedule_p.R), Git blob 23c403bb19b615177e8d61b9e6cc0200b5833e8f for data/schedule_p.rda, after sorting by code, accident year and age. These share an underlying source. This cross-check was separate from the routine build and followed scoring.

## Definitions

* 146 entities × 10 accident years (1988–1997) × 10 annual ages (1–10). Calendar year equals accident year plus lag minus one. The final calendar year is 2006. These are development cells, not individual policies.
* Amounts in the tables follow the Schedule P reporting convention of USD thousands. The report divides by 1,000 for USD millions. See the [NAIC Schedule P instructions](https://content.naic.org/sites/default/files/call_materials/041426%20CASTF%20Materials.pdf) and a [contemporary filing](https://www.sec.gov/Archives/edgar/data/74260/000007426001000011/0001.txt). The R object has no unit attribute. The scale is an interpretation of the filing basis.
* Cumulated paid includes allocated expenses. Direct and assumed premium less ceded premium reconciles to net earned premium within one source unit. Use NetEP once per accident year. At 1997 there are 34 one-unit differences across 1,460 entity-years.
* The field IBNR includes bulk reserves. Following the [CAS triangle example](https://opensourcesoftware.casact.org/chain-ladder), subtract it from cumulative incurred to estimate reported incurred, then subtract paid to derive case outstanding. Do not use these diagnostic values to estimate the paid pattern. Do not equate AboveCase with ultimate IBNR.
* Only 8,030 cells are visible in 1997 and 6,570 remain hidden. Of 109 single entities, 64 have strictly positive premium in every visible accident year. We exclude all 37 group-level entities. The largest qualified single is Hastings Mut Ins Co, code 14176. The others form the peer pool.
* A decrease in cumulative paid yields a signed payment increment. Keep such movements. The data alone cannot establish why a payment was reversed.

## Method references

Thomas Mack (1993), Distribution-free Calculation of the Standard Error of Chain Ladder Reserve Estimates, ASTIN Bulletin 23(2), 213–225. Ronald Bornhuetter and Ronald Ferguson (1972), The Actuary and IBNR, Proceedings of the Casualty Actuarial Society 59, 181–195. The internal premium assumption and finite development horizons in this study are modelling choices.
