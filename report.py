"""Render a static research note for the fixed historical study."""
def render(forecasts, outcomes, summary, diag):
    def row(table,**criteria):
        a=[x for x in table if all(x[k]==str(v) for k,v in criteria.items())]
        if len(a)!=1:
            raise ValueError(criteria)
        return a[0]
    def value(m,key='Forecast',y=1997,b='Case',t='ToAge',c='Youngest2'):
        return float(row(summary,Cutoff=y,Book=b,Method=m,Cohort=c,Target=t)[key])/1000
    def result(m,ay):
        return row(outcomes,Cutoff=1997,Book='Case',Method=m,AY=ay,Target='ToAge')
    def pred(ay):
        return row(forecasts,Cutoff=1997,Book='Case',Method='CL',AY=ay)
    def num(z):
        return f'{z:,.2f}'
    def money(v):
        return '$'+num(v)+'m'
    def bar(label,v,colour):
        return f'<div class="bar"><span>{label}</span><div class="track"><div style="width:{100*v/30:.4f}%;background:{colour}"></div></div><b>{money(v)}</b></div>'
    def table(headings,rows):
        headers=''.join('<th scope="col">'+x+'</th>' for x in headings)
        data=''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in line)+'</tr>' for line in rows)
        return f'<div class="scroll"><table><thead><tr>{headers}</tr></thead><tbody>{data}</tbody></table></div>'
    colours=['#263e4c','#08756e','#963854']
    cl,bf,actual=value('CL'),value('BF'),value('CL','Observed')
    bars=''.join(bar(k,x,c) for k,x,c in zip(['Observed','Chain Ladder','BF'],[actual,cl,bf],colours))
    main=[]
    for t,label in [('Next','1998 payments'),('ToAge','Through age 10')]:
        main.append([label]+[num(value(m,k,t=t)) for m,k in [('CL','Observed'),('CL','Forecast'),('BF','Forecast'),('CL','SumAbsolute'),('BF','SumAbsolute')]])
    hist=[]
    for y,company in [(1995,'Generali US Branch'),(1996,'Hastings Mutual'),(1997,'Hastings Mutual')]:
        hist.append([str(y)+' · '+company,y-1987]+[num(value(m,'SumAbsolute',y,b)) for b in ('Case','Peers') for m in ('CL','BF')])
    ay=[]
    for year in (1996,1997):
        v=result('CL',year)
        ay.append([year]+[num(float(z)/1000) for z in (v['Opening'],v['Observed'],v['Forecast'],result('BF',year)['Forecast'],v['Error'],result('BF',year)['Error'])])
    a=pred(1997)
    paid=float(a['Paid'])
    fraction=float(a['PaidFraction'])
    realised=paid/float(result('CL',1997)['ObservedCumulative'])
    prior=float(row(diag,Cutoff=1997,Book='Case')['Prior'])
    se=float(row(diag,Cutoff=1997,Book='Case')['CLTotalSE'])/1000
    return """<!doctype html><html lang="en-GB"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Motor reserving | A historical backtest</title>
<style>
*{box-sizing:border-box}body{background:#f1f3f1;color:#1c303b;margin:0;font:16px/1.48 -apple-system,BlinkMacSystemFont,Arial,sans-serif}
main{margin:24px auto;max-width:940px;background:white;padding:5% 6%;padding:clamp(20px,5vw,64px);border-top:6px solid #81324b}
header,footer{display:flex;justify-content:space-between;gap:1em;border-bottom:1px solid #bdc7ca;padding-bottom:11px;color:#53616b;font-size:.85em}
header{padding-top:9px}header b,small,h2{color:#81324b}h1,h2{font:normal 2.5em/1.12 Georgia,serif;margin:.65em 0 .4em;letter-spacing:-.02em}
h2{font-size:1.7em;margin-top:1.1em}p{margin:.65em 0}small{letter-spacing:.085em;font-weight:bold;font-size:.76em}
.intro{font:normal 1.22em/1.45 Georgia,serif}section+section{margin-top:38px;padding-top:28px;border-top:2px solid #81324b}
figure{margin:1.4em 0;padding:1em 0;border-top:2px solid #81324b;border-bottom:1px solid #ccd5d9}
.bar{display:grid;grid-template-columns:24% 1fr 19%;gap:8px;align-items:center;margin:14px 0;font-size:.95em}
.track{height:19px;background:#eef1f1}.track div{height:100%;print-color-adjust:exact;-webkit-print-color-adjust:exact}
.bar b{text-align:right;font-variant-numeric:tabular-nums}.sub,figcaption{font-size:.87em;color:#47606d}
table{width:100%;border-collapse:collapse;font-size:.91em;font-variant-numeric:tabular-nums;white-space:nowrap}
td,th{padding:8px 7px;text-align:right;border-bottom:1px solid #d6dedf}th{font-size:.92em;color:#344e59;border-bottom:1px solid #78919b}
td:first-child,th:first-child{text-align:left;padding-left:0}.scroll{overflow:auto;margin:.7em 0}
aside{background:#f1f7f5;padding:14px 18px;border-left:4px solid #08756e;margin:1.3em 0}
footer{margin-top:24px;border-top:1px solid #bdc7ca;border-bottom:none;padding-top:10px}
@media(max-width:580px){body{font-size:15px}main{margin:0}h1{font-size:2em}.bar{font-size:.86em;grid-template-columns:28% 1fr 22%}}
@page{size:A4;margin:17mm}
@media print{body{font-size:10.7pt;background:white}main{margin:0;padding:0;max-width:none}section+section{break-before:page;margin:0;padding-top:10px}.scroll{overflow:visible}}
</style></head>""" + f"""
<body><main><section><header><b>Aws Khalid · General insurance</b><span>Research note 01 &nbsp; / &nbsp; December 2026</span></header>
<h1>How much was left to pay?</h1>
<small>US PRIVATE PASSENGER AUTO &nbsp; / &nbsp; 31 DECEMBER 1997</small>
<p class="intro">Hastings Mutual paid a further {money(actual)} on the 1996 and 1997 accident years through development age ten. Chain Ladder overstated these payments by {money(cl-actual)}. Bornhuetter-Ferguson (BF) overstated them by {money(bf-actual)}.</p>
<figure><b>Remaining payments for the two youngest accident years</b>{bars}
<figcaption>Nominal USD millions. Each bar starts at zero. The observed amount covers later payments on the same claims cohorts, including allocated expenses.</figcaption></figure>
<h2>Where the estimates went wrong</h2>
{table(['Accident year','Paid to date','Later paid','CL','BF','CL error','BF error'],ay)}
<p class="sub">USD millions. CL and BF forecast later payments. Positive errors mean that the method overestimated payments. Figures are rounded separately.</p>
<p>In 1997, the youngest year had already paid {realised:.1%} of its eventual age-ten total. The historical pattern suggested only {fraction:.1%}. Applying that pattern to {money(paid/1000)} of paid claims implied more development than followed.</p>
<p>BF also used an expected loss ratio of {prior:.1%} from the oldest three years. The 1997 cohort reached {float(result('CL',1997)['ObservedCumulative'])/float(a['Premium']):.1%} of net earned premium by age ten. A 10% relative cut to the BF prior still produces {money(value('BF_low'))} for both years combined.</p>
<aside><b>Working recommendation.</b> Use paid Chain Ladder as the benchmark for this historical case. Investigate settlement speed and changes in premium adequacy before relying on either estimate. The figures alone cannot identify the cause of the change.</aside>
</section><section><small>METHOD REVIEW &nbsp; / &nbsp; 02</small><h2>Does the conclusion depend on the horizon?</h2>
{table(['Horizon','Observed','CL','BF','CL abs. error','BF abs. error'],main)}
<p class="sub">Hastings Mutual, two youngest accident years, USD millions. Absolute errors are summed across accident years. The first row is included in the second.</p>
<p>Across all nine immature years, CL estimated {money(value('CL',c='All'))} and BF estimated {money(value('BF',c='All'))} against {money(value('CL','Observed',c='All'))} paid through age ten. The aggregate CL prediction standard error under Mack’s assumptions was {money(se)}. The final link has one observed pair and its variance is extrapolated.</p>
<h2>Earlier valuations and other insurers</h2>
{table(['Valuation · insurer','End age','Case CL','Case BF','Peers CL','Peers BF'],hist)}
<p class="sub">Sum of absolute errors in remaining payments for the two youngest years, USD millions. Compare methods within each book. The books differ in size, the windows overlap and the 1995 selection differs.</p>
<p>The lower CL error persists across these comparisons. Aggregation can still hide offsetting misses. For the 1997 peer pool across all immature years, the next-year CL total missed by {money(value('CL','AbsoluteNet',b='Peers',t='Next',c='All'))}, while absolute errors by year added up to {money(value('CL','SumAbsolute',b='Peers',t='Next',c='All'))}.</p>
<h2>What the backtest can establish</h2>
<p>The CAS Schedule P sample contains 146 reporting entities. At each date we selected the single insurer with the largest total net earned premium among those with positive premiums in every visible year. In 1997, 63 other eligible single insurers formed the comparison pool.</p>
<p>Only the upper triangle informed the paid development factors and BF prior. The primary comparison used the 1996 and 1997 accident years through age ten. Later amounts remained outside the fit. Development beyond ten years, discounting and capital requirements are outside scope.</p>
<p>One negative paid increment in the main triangle warrants review before applying a Poisson bootstrap. A zero paid cell prevents a conventional Mack estimate for the 1995 case. The sample cannot establish which method will perform best for a new portfolio.</p>
<footer><span>Source · CAS R Actuarial Workshops, ppauto</span><span>Schedule P · Accident years 1988–1997</span></footer>
</section></main></body></html>"""
