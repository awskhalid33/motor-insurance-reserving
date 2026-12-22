"""Compile the historical report from verified runs, using only the standard library."""
import csv
from statistics import NormalDist
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if Path.cwd() != root:
    raise SystemExit('Run from the repository root')
subprocess.run([sys.executable, 'audit/check.py'], check=True)
subprocess.run([sys.executable, 'comparison/verify.py'], check=True)
diag = Path('runs/diagnostics')
manifest = json.loads((diag/'manifest.json').read_text())
for key, folder in [('outputs',diag),('sources',root)]:
    for file, digest in manifest[key].items():
        if hashlib.sha256((folder/file).read_bytes()).hexdigest() != digest:
            raise ValueError('Changed '+file)


def read(name):
    with open('runs/'+name+'.csv', encoding='utf8') as f:
        return list(csv.DictReader(f))


def one(rows, **keys):
    hit, = [r for r in rows if all(r[k]==str(v) for k,v in keys.items())]
    return hit


def money(x):
    return f'{float(x)/1000:.2f}'


def table(header, rows):
    def line(tag, row):
        return '<tr>'+''.join(f'<{tag}>{x}</{tag}>' for x in row)+'</tr>'
    return '<table>'+line('th',header.split('|'))+''.join(line('td',r) for r in rows)+'</table>'


def bars(rows, limit):
    svg = [f'<svg font-family="Arial, Helvetica, sans-serif" font-size="13" role="img" aria-label="Amounts in USD millions" viewBox="0 0 640 {len(rows)*32}" xmlns="http://www.w3.org/2000/svg">']
    for i,(name,x,colour) in enumerate(rows):
        y = 32*i
        svg.append(f'<text font-family="Arial, Helvetica, sans-serif" font-size="13" x="0" y="{y+21}">{name}</text><rect x="189" y="{y+6}" height="19" width="{380*x/limit:.2f}" fill="{colour}"/><text font-family="Arial, Helvetica, sans-serif" font-size="13" x="633" y="{y+21}" text-anchor="end">{x:.2f}</text>')
    return ''.join(svg)+'</svg>'


is_committee = False
pages = []
def page(label, title, body, source):
    if not pages:
        body = '<p class="notice">Independent student study using public Schedule P data. Not affiliated with, commissioned by or reviewed by Hastings Mutual. The reserving committee is hypothetical.</p>' + body
    pages.append(f"""<section><header><b>{'Motor reserving' if not is_committee else 'Reserving committee'}</b><span>{label}</span></header>
<h1>{title}</h1>{body}<aside>{source}</aside>
<footer><span>Aws Khalid &nbsp; / &nbsp; December 2026</span><span>{'Technical review' if not is_committee else 'Committee paper'} &nbsp; / &nbsp; {len(pages)+1:02}</span></footer></section>""")


summary = read('baseline/summary')
def case(m, cohort='Youngest2', target='ToAge', year=1997, book='Case'):
    return one(summary, Method=m, Cohort=cohort, Target=target, Cutoff=year, Book=book)


teal, wine, blue = '#11685f','#86344b','#345571'
chart = bars([(name,float(case(m)[k])/1000,c) for name,m,k,c in [
    ('Observed','CL','Observed',blue),('Chain Ladder','CL','Forecast',teal),
    ('Bornhuetter-Ferguson','BF','Forecast',wine)]],30)
rows = []
for group, label in [('Youngest2','1996 and 1997'),('All','1989 to 1997')]:
    for t, horizon in [('Next','1998'),('ToAge','To age ten')]:
        a,b = [case(m,group,t) for m in ('CL','BF')]
        rows.append([label,horizon,money(a['Observed']),money(a['SumAbsolute']),money(b['SumAbsolute'])])
page('US private passenger auto liability and medical cover','How much remained to be paid?',f"""
<div>At the end of 1997, paid Chain Ladder projected $23.03m for Hastings Mutual’s two youngest accident years. Payments through development age ten totalled $18.86m. Bornhuetter-Ferguson projected $27.93m.</div>
<h3>Remaining payments for accident years 1996 and 1997 &nbsp; · &nbsp; USD millions</h3>
{chart}
<p>Chain Ladder (CL) missed by $4.16m, compared with $9.07m for Bornhuetter-Ferguson (BF). Both methods overestimated both years. Under the original scoring rule, the lower sum of absolute errors favoured paid CL for this comparison.</p>
<h2>How the comparison changes with the horizon</h2>
{table('Accident years|Payments|Observed|CL error|BF error',rows)}
<small>USD millions. Each error sums the absolute differences between forecast and observed payments by accident year. The 1998 amounts cover only claims from the listed years.</small>
<p>Across all nine immature years, CL projected $27.17m against $22.63m paid. Its net overestimate of $4.54m was smaller than the sum of absolute errors because some accident years offset others.</p>
<h2>How much did the history matter?</h2>
<p>Using only the latest five matched pairs per link where available lowered the nine-year CL forecast to $26.62m. Using three lowered it to $25.64m. Both remained above the observed total. We examined these windows after scoring and retained the original estimate.</p>
<h2>Recommendation</h2>
<p>We chose paid CL as the benchmark using later payments. We could not have made that choice on this evidence in 1997. Reported CL was closer for Hastings in 1995 and 1996 (page six). Keep the choice open for future valuations. The backtest ends at age ten and cannot establish the adequacy of a booked liability.</p>
""",'Primary evaluation &nbsp; / &nbsp; PROTOCOL.md and baseline/summary.csv. Window sensitivity from diagnostics/stress.csv. Amounts are nominal, net of reinsurance, including allocated expenses. All tables use unrounded inputs.')
pattern = [r for r in read('baseline/pattern') if r['Book']=='Case' and r['Cutoff']=='1997']
links = [[r['Age']+' to '+str(int(r['Age'])+1),r['Pairs'],f"{float(r['Link']):.5f}",f"{100*float(r['PaidFraction']):.2f}%"] for r in pattern]
page('Data and estimation','What was known at valuation?',f"""
<p>The CAS Schedule P file contains 14,600 records across 146 entity codes, ten accident years and ten development ages. Age one is the end of the accident year. For the 1997 fit, only 55 cells per entity were visible. Each later payment remained outside the fit.</p>
<p>We required single entities with positive net earned premium every year. Hastings Mutual had the largest cumulative premium among the 64 eligible entities. We pooled the other 63 before estimating their factors. A later study fitted insurers separately.</p>
<h3>Hastings Mutual &nbsp; · &nbsp; Cumulative paid development at 31 December 1997</h3>
{table('Age interval|Matched years|Link factor|Paid at start¹',links)}
<small>¹ Estimated share of age-ten payments made by the start of the interval. Each link divides the sum of later cumulative payments by the earlier sum for the same years.</small>
<h2>Two estimates from the same pattern</h2>
<p>Let <i>C</i> be cumulative paid and <i>p</i> the reciprocal of the product of remaining links. CL projects further payments of <b>C × (1/p − 1)</b>. BF projects <b>E × (1 − p)</b>, where <i>E</i> is net earned premium times the expected loss ratio.</p>
<p>The ratio of 89.28% came from projected age-ten payments for 1988–90 divided by their total premium. This internal prior shares the CL pattern. It can misrepresent younger years if premiums, claims costs or business mix change.</p>
""",'Source &nbsp; / &nbsp; Casualty Actuarial Society, ppauto.rda. See DATA.md and baseline/pattern.csv. The historical file cannot reconstruct the exact information in each original filing. Reserve1997 is excluded.')
bridge = [r for r in read('diagnostics/bridge') if r['Cutoff']=='1997' and r['Book']=='Case' and int(r['AY'])>=1996]
brows = [[r['AY']]+[f'{float(r[k])*100:.2f}%' for k in ('ExpectedPaidShare','RealisedPaidShare')]+[money(r[k]) for k in ('CLError','BFMinusCL','BFError')] for r in bridge]
dates = []
for y in range(1995,1998):
    dates.append([y,y-1987,'Generali US' if y==1995 else 'Hastings Mutual']+[money(case(m,year=y,book=b)['SumAbsolute']) for b in ('Case','Peers') for m in ('CL','BF')])
page('Error attribution','Why did the estimates overshoot?',f"""
<div>Accident year 1997 accounted for $3.30m of the $4.16m CL overestimate on the two youngest years. It also accounted for $4.21m of the additional $4.91m projected by BF.</div>
<h3>1997 valuation &nbsp; · &nbsp; Paid shares and signed errors in USD millions</h3>
{table('Year|Fitted share|Actual share|CL error|BF less CL|BF error',brows)}
<small>Actual share equals paid at valuation divided by observed cumulative paid at age ten. A positive error means the estimate exceeded subsequent payments.</small>
<p>By year-end, the 1997 cohort had paid 37.32% of its eventual age-ten amount. CL assumed 31.95%. Dividing the opening paid by the smaller share produced too high an estimate. Faster settlement and lower subsequent costs can both explain this pattern.</p>
<p>BF changes CL by <b>(1 − p) × (E − C/p)</b>. The prior raised the projection most where little had been paid. Reducing the prior by 10% still left a $25.14m forecast for both young years combined, above the $23.03m CL estimate.</p>
<h2>Earlier valuations and pooled experience</h2>
{table('Cut-off|End age|Case insurer|CL|BF|Pool CL|Pool BF',dates)}
<small>Sum of absolute errors in USD millions for the two youngest years at each date. The first CL and BF columns refer to the case insurer. The peer pool is fitted as one book.</small>
<p>The 1996 case result was close. In 1995 the selected insurer changed and the prior reached 172.49%. The case and peer books have different volumes. Compare methods within each book. Overlapping observations and changing endpoints prevent treating these rows as independent replications.</p>
""",'Evidence &nbsp; / &nbsp; baseline/summary.csv, baseline/diagnostics.csv and diagnostics/bridge.csv. The attribution was calculated after scoring.')
audit = read('audit/influence')
def comparison(r,label):
    return [label,r['CLWins']+'/'+r['N']]+[f"{float(r[k]):.2f}" for k in ('CL_USDm','BF_USDm')]+[f"{float(r['ReductionPct']):.2f}%"]
primary = [comparison(one(audit,Target=t,Cohort=c,Basis='Original'),label) for t,c,label in [
    ('ToAge','Youngest2','Age ten, youngest two'),('ToAge','All','Age ten, all nine'),
    ('Next','Youngest2','1998, youngest two'),('Next','All','1998, all nine')]]
alternate = [comparison(one(audit,Target='ToAge',Cohort='Youngest2',Basis=k),label) for k,label in [
    ('ExcludeTop5','Exclude five largest'),('AbsoluteNet','Offset within insurer')]]
page('Exploratory insurer panel','Did the largest insurers decide the result?',f"""
<div>Excluding the five largest insurers by premium reduced CL’s advantage from 25.32% to 20.02%. CL still produced the smaller error for 35 of the remaining 58 insurers.</div>
<p>We fitted each eligible 1997 insurer separately. One had negative cumulative paid and could not support the selected approach. The remaining 63 include Hastings Mutual. This sample differs from the 63 entities pooled in the original comparison.</p>
<h3>Insurer-level comparison &nbsp; · &nbsp; Aggregate absolute errors in USD millions</h3>
{table('Horizon and cohort|CL wins|CL|BF|Reduction',primary)}
<small>Each win counts one insurer. Dollar totals give larger errors more weight. Reduction equals (BF error − CL error) / BF error. Both methods use identical observations.</small>
<h2>Two checks on the primary comparison</h2>
{table('Age ten, youngest two|CL wins|CL|BF|Reduction',alternate)}
<p><b>Size.</b> We ranked insurers by net earned premium over 1988–97. Removing the largest five roughly halved the dollar gap, from $32.28m to $16.56m. Removing one insurer at a time from the original panel left a gap of $18.59m to $36.27m in favour of CL.</p>
<p><b>Offsetting errors.</b> Taking the absolute value after adding each insurer’s signed errors allows an overestimate in one year to offset an underestimate in another. That measure better represents an insurer’s total funding error but can hide a weak cohort estimate.</p>
<p>BF still won for 25 insurers on the original comparison. The outcome depends on this internal prior and this sample. An insurer with an independently supported loss ratio could reach a different conclusion.</p>
""",'Evidence &nbsp; / &nbsp; panel/scores.csv and audit/influence.csv. These checks use previously scored outcomes. They provide sensitivity evidence without a fresh holdout.')
comparison = read('comparison/summary')
names = {'CL':'Paid CL','BF':'Original BF','Cape':'Cape Cod','ReportedCL':'Reported CL proxy','PaidBridge':'Reported with paid pattern'}
def result(m, year=1997, cohort='All'):
    return one(comparison,Year=year,Method=m,Cohort=cohort)

def fmt(x):
    return f"{float(x):.2f}"

def compare_rows():
    for m,name in names.items():
        r = result(m)
        yield [name]+[fmt(r[k]) for k in ['Absolute','Net','HastingsAbs','HastingsForecast']]

cross = table('Method|Panel error|Panel net|Case error|Case forecast',compare_rows())
history = [[y,result('CL',y)['N']]+[fmt(result(m,y)['Absolute']) for m in names] for y in range(1995,1998)]
sensitivity = read('comparison/sensitivity')
def tests():
    for rule,label in [('Original','All insurers'),('ExcludeTop5','Remove largest five'),('NonnegativeReported','Remove signed triangle'),
                       ('AbsoluteNet','Offset within insurer'),('ReportedEndpoint','Reported endpoint')]:
        r=one(sensitivity,Cohort='All',Rule=rule)
        yield [label,r['N'],r['ReportedWins'],fmt(r['PaidUSDm']),fmt(r['ReportedUSDm'])]
page('Exploratory methods','What did reported claims add?',f"""
<div>Across 63 insurers, reported development reduced absolute error by 25.64% against paid CL. At Hastings Mutual in 1997, paid CL was closer by $0.59m. The two comparisons answer different questions.</div>
<h3>1997 valuation &nbsp; · &nbsp; Nine immature accident years, USD millions</h3>
{cross}
<small>Case means Hastings Mutual. Error sums absolute accident-year differences. Panel net sums signed differences across years and insurers. Each forecast covers remaining payments through age ten.</small>
<h2>Change the prior</h2>
<p>Cape Cod divides paid to date by the sum of each year’s net premium multiplied by its fitted paid share. It uses all ten years, including 1988. Replacing the original BF ratio with this estimate lowered the Hastings prior from 89.28% to 76.32%. The panel error fell from $179.12m to $135.51m, slightly below paid CL, although Cape Cod won for only 28 of 63 insurers.</p>
<h2>Change the development basis</h2>
<p>Subtracting bulk and IBNR from incurred gives reported amounts, including case outstanding. We develop these amounts with their own volume-weighted links. The reported CL proxy subtracts opening paid from projected end-age reported. This treats the end-age reported estimate as a proxy for paid.</p>
<p>Across the panel, $7.54m of case balances remained at the observed endpoints. A second approach multiplies projected end-age reported by the estimated unpaid fraction from the paid pattern. Its error was $113.00m. Both approaches depend on how insurers set case reserves.</p>
<p>For the original two Hastings years, the errors were $4.16m for paid CL, $4.30m for the combined approach, $4.70m for reported CL, $5.02m for Cape Cod and $9.07m for original BF.</p>
""",'Post-scoring evidence &nbsp; / &nbsp; comparison/summary.csv and by_year.csv. The later models use the same historical outcomes. They were introduced after the original decision.')
hastings = [[y,y-1987]+[fmt(result(m,y)['HastingsAbs']) for m in ('CL','ReportedCL','PaidBridge')] for y in range(1995,1998)]
page('Exploratory sensitivities','Did the same method win each year?',f"""
<h3>Hastings Mutual &nbsp; · &nbsp; All immature accident years, USD millions</h3>
{table('Valuation|End age|Paid CL|Reported CL|Combined',hastings)}
<small>Each entry sums absolute accident-year errors. Combined applies the paid pattern to projected reported claims. The number of immature accident years rises from seven to nine.</small>
<p>Reported CL was closer for Hastings in 1995 and 1996. Paid CL was closest in 1997. We tracked Hastings separately in 1995 because the original premium rule selected Generali that year. The overlapping windows cannot establish a lasting advantage.</p>
<h3>Insurer panel &nbsp; · &nbsp; Total absolute error, USD millions</h3>
{table('Year|N|Paid CL|BF|Cape Cod|Reported CL|Combined',history)}
<p>The combined method had the lowest panel error in 1995 and 1996. Reported CL led in 1997. The same insurer can appear in several years and the development endpoint changes.</p>
<h3>1997 sensitivity checks &nbsp; · &nbsp; Nine immature years, USD millions</h3>
{table('Comparison|Insurers|Reported wins|Paid CL|Reported CL',tests())}
<small>Each row changes one assumption. Remove the five largest by 1988–97 premium or separately remove insurer 11231, which had a negative reported cell.</small>
<p>Offsetting sums signed errors within each insurer before taking absolute values. The reported endpoint includes unpaid case balances and therefore changes the target. For the youngest two years alone, reported CL won for 42 of 63 insurers, with $67.12m of error against $95.18m for paid CL.</p>
""",'Evidence &nbsp; / &nbsp; comparison/summary.csv, sensitivity.csv and membership.csv. The corrected size test removes five insurers and retains 58.')
calendar = read('comparison/calendar')
adjacent = read('comparison/adjacent')
zs = sum(int(r['Z']) for r in calendar)
mu = sum(float(r['Expected']) for r in calendar)
sd = sum(float(r['Variance']) for r in calendar)**0.5
rho = sum(float(r['Spearman'])*float(r['Weight']) for r in adjacent)/sum(float(r['Weight']) for r in adjacent)
weight = sum(int(r['Weight']) for r in adjacent)
limit50, limit95 = [NormalDist().inv_cdf(p)/weight**0.5 for p in (.75,.975)]
if weight != 28 or not limit50 < abs(rho) < limit95:
    raise ValueError('Review the adjacent development commentary')
page('Model diagnostics','Do the paid links move together?',f"""
<div>Hastings Mutual’s calendar statistic was {zs}, below the approximate 95% reference interval of {mu-1.96*sd:.2f} to {mu+1.96*sd:.2f}. Treat the $2.49m Mack prediction standard error as conditional on assumptions that warrant review.</div>
<h3>Hastings Mutual &nbsp; · &nbsp; Individual paid development factors by calendar year</h3>
{table('Calendar year|Above median|Below median|At median|Smaller count',[[r[k] for k in ('Calendar','High','Low','Neutral','Z')] for r in calendar])}
<small>Every link is compared with the median for its development age. A median tie contributes to neither side. The calendar year is the year in which the link ends.</small>
<h2>Calendar-year effects</h2>
<p>Summing the smaller counts measures how often high and low factors occur together. In 1995 all six usable links were high. In 1997 six of seven were low. The equal-probability binomial approximation gives an expected sum of {mu:.2f} and standard deviation {sd:.2f}.</p>
<p>This pattern raises a concern about common calendar influences across accident years. It cannot identify a change in settlement practice. Check recoveries, claims handling and mix against transaction records before adjusting factors.</p>
<h2>Successive development ages</h2>
<p>The weighted Spearman statistic of {rho:.3f} falls outside <a href="https://www.actuaries.org.uk/system/files/documents/pdf/crm2-D6.pdf#page=44">Mack’s central 50% range</a> (±{limit50:.3f}) but inside the 95% range (±{limit95:.3f}). The narrower screen flags about half of cases under zero correlation. Investigate the pattern, but the evidence is insufficient to reject zero correlation at the 5% level.</p>
""",'Exploratory diagnostics &nbsp; / &nbsp; comparison/calendar.csv and adjacent.csv. Mack, Claims Reserving Manual, D6, Appendix G. Weights equal shared pairs less one and sum to 28.')
sim = [[r['Years']]+[money(r[k]) for k in ['Observed','Mean','SD','P025','P975']]+[r['PercentBelowObserved']+'%'] for r in read('diagnostics/simulation')]
page('Uncertainty and model assumptions','How reliable was the range?',f"""
<p>For all nine Hastings Mutual years, the Mack process and parameter standard errors were $1.97m and $1.52m. Combining their variances gives a prediction standard error of $2.49m. The $22.63m outcome was near the lower end of the approximate $22.30m to $32.04m range.</p>
<h2>What the approximation assumes</h2>
<p>Mack allows different variability by age. It assumes independent accident years, a common expected link at each age and link variance inversely proportional to cumulative paid. Shared estimated factors introduce covariance between forecasts. The final link has one pair. Its variance is the minimum of the preceding two estimates and the square of the more recent estimate divided by the earlier one.</p>
<p>Adding and subtracting 1.96 standard errors imposes a normal approximation. Only 45 of 59 eligible insurer totals fell inside it. Twelve fell below and two above. Four further insurers lacked a supported error estimate. Common calendar effects and skewness could both compromise coverage.</p>
<h3>Hastings Mutual &nbsp; · &nbsp; 10,000 simulations, USD millions</h3>
{table('Years|Observed|Mean|SD|2.5%|97.5%|Below¹',sim)}
<small>¹ Percentage of simulations strictly below the observed total. The two-year row covers 1996 and 1997. Both rows use payments through age ten.</small>
<p>The 1989 cohort had a negative $1,000 increment. For simulation only, replacing consecutive $6,000 and −$1,000 increments with $5,000 and zero preserved total paid. The resulting CL forecast rose by about $4,054. The original forecasts retain the signed movement.</p>
<p>We fitted accident-year and age effects to 55 increments using a log link. Each draw simulated a history, refitted the links and simulated subsequent payments from the new diagonal. The scaled Poisson law fixes dispersion at 71.46 in source units and rules out future negative payments. It omits shared calendar shocks.</p>
<p>Only nine insurers supported the separate unadjusted simulation study. Four simulated ranges and three normal ranges contained the outcome. This comparison is too small to select a distribution.</p>
""",'Evidence &nbsp; / &nbsp; diagnostics/simulation.csv, adjustment.csv and panel/coverage.csv. No BF range, tail allowance or one-year capital estimate is implied.')
cash = read('panel/cashflows')
scenarios = [[name,money(cash[0][k]),money(sum(float(r[k]) for r in cash))] for k,name in [
    ('Payment','Original development'),('Extra3','Additional 3% per year'),('Extra5','Additional 5% per year'),('Faster','Earlier settlement')]]

barsvg = (root/'runs/monitor/windows.svg').read_text().replace('<text ', '<text style="font-family:Arial,Helvetica,sans-serif;font-size:14px" ')
page('Monitoring and controls','What should the next review test?',f"""
<p>We held the endpoint at age eight and followed 58 insurers with supported estimates across all three valuations and the original age-ten review. This selection uses later eligibility. It differs from the size exclusion on page four.</p>
<h3>Observed payments relative to the nominal 95% range &nbsp; · &nbsp; 58 insurers</h3>
<small><b style="color:#903550">Below range</b> &nbsp; / &nbsp; <b style="color:#13675f">Inside range</b> &nbsp; / &nbsp; <b style="color:#536a80">Above range</b></small>
{barsvg}
<small>Bars count insurers. Percentages give the share inside the range. The same accident years and payments can enter more than one valuation.</small>
<p>Seven insurers fell below the range at least twice. For the twelve below the original 1997 age-ten range, the youngest two years contributed $26.80m of the $41.19m combined overestimate. Review settlement speeds and claim mix before changing the pattern.</p>
<h2>Separate liquidity from total cost</h2>
{table('Hastings Mutual, USD millions|1998|Through age ten',scenarios)}
<p>Additional inflation compounds until payment. Bringing one fifth of later payments into 1998 raises first-year cash needs by $2.51m without changing the nominal total. Neither scenario estimates the likelihood of the change.</p>
<p><b>At the next valuation</b>, reconcile paid movements to the ledger, separate recoveries and compare open counts, severity and settlement rates by maturity. Freeze the payment schedule before reviewing the next diagonal. Test any revised prior or range on unused experience.</p>
""",'Evidence &nbsp; / &nbsp; monitor/windows.csv, repetition.csv and panel/cashflows.csv. Python reconstructed 1,134 forecast rows and 251 insurer windows from source. This arithmetic check does not validate assumptions or repeat the simulations.')
rec, = read('comparison/reconciliation')
balance = table('Hastings Mutual at 31 December 1997|USD millions',[
    [label,f"{float(rec[k])/1000:.3f}"] for label,k in [('Posted reserve field, counted once','Posted'),
    ('Incurred less paid, all ten accident years','Diagonal'),('Difference requiring reconciliation','Unallocated'),
    ('Included balance for 1988 at age ten','Mature'),('Incurred less paid, 1989–97','Immature')]])
page('Decision record and references','Where does the evidence stop?',f"""
{balance}
<p>Incurred of $145.766m less paid of $115.825m gives the full diagonal. The source repeats the posted field across rows. We read it once after scoring. The file does not allocate the $1.437m difference. The $27.17m benchmark excludes payments beyond age ten, so a direct deduction from the posted balance would be unjustified.</p>
<h2>Decision record</h2>
<p><b>Original study.</b> Selection used visible premium. We retained signed movements and allowed a zero paid cell for Generali in 1995, withholding its Mack estimate. The protocol and original results share a commit. Hashes check the saved files and provide no independent timestamp.</p>
<p><b>After scoring.</b> Retain paid CL for the 1997 Hastings benchmark. Prioritise reported development for a separate prospective test. Fix the population, endpoint, treatment of open cases and error measure before seeing new outcomes.</p>
<p><b>Verification.</b> A separate Python calculation checked 1,542 accident-year rows, 1,930 scores and ten sensitivities against the R analysis. This checks arithmetic under the same assumptions. It does not reproduce the stochastic draws or establish future performance.</p>
<h2>Research and professional context</h2>
<p>Meyers examines changing settlement rates in paid claims. Faster settlement can leave historical paid factors too high. Our 1997 paid CL forecasts exceeded payments by $69.04m across 63 insurers. The backtest cannot isolate the cause. Leong, Wang and Chen found understated ODP bootstrap risk. Our nine eligible insurers offer limited evidence on coverage.</p>
<small>Methods &nbsp; / &nbsp; Mack (1993), ASTIN Bulletin 23(2), 213–225. Bornhuetter and Ferguson (1972), PCAS 59, 181–195. <a href="https://actuaries.org/app/uploads/2025/07/Meyers_Shi_Paper_Madrid2011.pdf">Meyers and Shi</a> · <a href="https://www.casact.org/sites/default/files/2021-02/08-Meyers.pdf">Meyers, Stochastic Loss Reserving Using Bayesian MCMC Models, CAS Monograph 8</a> · <a href="https://variancejournal.org/article/120827.pdf">Leong, Wang and Chen</a> · <a href="https://search.r-project.org/CRAN/refmans/ChainLadder/html/cyEffTest.html">Calendar test</a>.</small>
""",'UK context &nbsp; / &nbsp; FRC <a href="https://www.frc.org.uk/library/standards-codes-policy/actuarial/tas-100/">TAS 100</a> and <a href="https://www.frc.org.uk/library/standards-codes-policy/actuarial/tas-200/">TAS 200</a> inform documentation of assumptions and uncertainty. This educational US study makes no claim of formal applicability or compliance.')
technical = pages
is_committee = True
pages = []
page('US private passenger auto &nbsp; / &nbsp; Historical review','Hastings Mutual reserve review',f"""
<div>Use $27.17m as the historical benchmark for further payments on accident years 1989–97 through development age ten. Defer any release until the posted balance and payments beyond age ten can be assessed.</div>
<p>We chose paid Chain Ladder (CL) using payments unknown at year-end 1997. Its absolute errors on the two youngest years totalled $4.16m against $9.07m for BF. Across nine years, actual payments totalled $22.63m.</p>
<h3>Remaining payments for nine immature years &nbsp; · &nbsp; USD millions</h3>
{bars([('Observed',22.632,blue)]+[(names[m],float(result(m)['HastingsForecast']),teal if m=='CL' else wine) for m in ('CL','ReportedCL','Cape','BF')],35)}
<small>Selected methods. Original Bornhuetter-Ferguson (BF) uses a loss ratio of 89.28% from three older years. Cape Cod uses 76.32% from all ten years. The combined method, at $27.30m, applies the paid pattern to projected reported claims.</small>
<h2>What the balance covers</h2>
{balance}
<p>The posted field exceeds the full diagonal by $1.437m. Obtain the original filing breakdown before attributing that difference to older claims or other items. The benchmark includes no tail allowance because the tail was not estimated.</p>
<h2>What drove the miss?</h2>
<p>The two youngest years accounted for $4.16m of the $4.54m net overestimate. For accident year 1997, 37.32% of the age-ten amount had already been paid against an assumed 31.95%. Test settlement timing and claims costs separately.</p>
""",'Scope &nbsp; / &nbsp; CAS Schedule P. Nominal US dollars, net of reinsurance, including allocated expenses. This retrospective comparison is undiscounted and does not assess a current booked reserve.')
page('Wider evidence and controls','Which method merits a wider trial?',f"""
<div>Test reported development on fresh experience. Across 63 insurers it reduced total absolute error by 25.64% against paid CL and was closer for 46 insurers. For Hastings, paid CL was closer in 1997. Reported CL was closer in 1995 and 1996. Keep the choice open for future valuations.</div>
<h3>1997 insurer panel &nbsp; · &nbsp; Absolute errors in USD millions</h3>
{table('Comparison|Insurers|Reported wins|Paid CL|Reported CL',list(tests())[:3])}
<p>Reported claims include amounts still outstanding on open cases. At the observed endpoints these balances totalled $7.54m. A second approach combining reported estimates with paid development reduced error to $113.00m from $138.26m for paid CL. Check case reserving practices before transferring the result.</p>
<h2>How much confidence should we place in the range?</h2>
<p>The Hastings Mack prediction standard error was $2.49m. The calendar statistic of 8 fell outside the approximate 95% limits of 9.38–17.12. Adjacent correlation ({rho:.3f}) fell outside Mack’s 50% range (±{limit50:.3f}) but inside the 95% range (±{limit95:.3f}). Review both assumptions before relying on the estimate.</p>
{barsvg}
<small>Matched sample of 58 insurers through age eight. From left to right the bars count outcomes below, inside and above the nominal range. Percentages show the share inside. The windows overlap.</small>
<p>In the separate age-ten assessment, only 45 of 59 totals fell inside nominal 95% ranges. Twelve were below and two above. Four insurers lacked a supported standard error. Require a separate uncertainty review before relying on these ranges.</p>
<h2>Actions before the next valuation</h2>
<p><b>Claims</b> should reconcile open cases, recoveries and settlement rates. <b>Finance</b> should test liquidity. Accelerating one fifth of later payments adds $2.51m to 1998 cash needs. <b>Reserving</b> should test inflation separately. An extra 5% annually increases projected payments to $29.72m.</p>
""",'Decision boundary &nbsp; / &nbsp; The protocol set the test, leaving the choice of method open. Additional methods, panels and diagnostics followed scoring.')
style = """
@page{size:A4;margin:15mm 18mm}
body{font:16px/1.45 Arial,sans-serif;color:#203545;background:#edf1f1;margin:0}
section{background:white;max-width:800px;padding:5%;margin:22px auto}
a{color:#11685f}header,footer{display:flex;justify-content:space-between;color:#506573;font-size:.88em;border-bottom:1px solid #acbdc1;padding-bottom:8px}
header b,h2{color:#843349}
h1,h2{font:normal 2.23em/1.08 Georgia,serif;margin:.58em 0 .36em}
h2{font-size:1.52em}
h3{border-top:2px solid #843349;padding-top:8px;font-size:1em;margin:1em 0 .36em}
p{margin:.65em 0}
.notice{font-size:.92em;color:#644055;font-weight:600}
div{font:normal 1.18em/1.35 Georgia,serif;background:#eef6f4;border-left:4px solid #11685f;padding:11px 14px}
table{border-collapse:collapse;width:100%;font-size:.94em}
td,th{text-align:right;border-bottom:1px solid #c4ced1;padding:5px 3px}
td:first-child,th:first-child{text-align:left}
svg{width:100%;display:block;height:auto;fill:#213544}
small,aside{color:#4a606b;font-size:.86em;display:block;margin-top:7px}
footer{margin-top:14px;border-top:1px solid #acbdc1;padding-top:9px;border-bottom:0}
@media print{body{background:white;font-size:10.45pt;line-height:1.4}section{margin:0;padding:0}section:first-child{line-height:1.32}section:first-child p{margin:.48em 0}section:first-child h2{margin-top:.4em}section+section{break-before:page}}
"""
for file,content in [('technical',technical),('committee',pages)]:
    html = '<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Motor insurance reserving | '+file.title()+'</title><style>'+style+'</style><body>'+''.join(content)+'</body></html>\n'
    path = Path(__file__).with_name(file+'.html')
    if path.exists() and path.read_bytes()!=html.encode():
        raise SystemExit('Existing HTML differs. Preserved '+file)
    if not path.exists():
        with path.open('xb') as f:
            f.write(html.encode())
    print('Verified HTML',file)

for name,digest in json.loads(Path(__file__).with_name('checksums.json').read_text()).items():
    if hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()!=digest:
        raise SystemExit('Publication differs: '+name)
print('Both HTML reports rebuilt and both fixed PDF copies verified.')
