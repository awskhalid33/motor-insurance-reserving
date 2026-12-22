"""Reproduce the post-scoring insurer panel and check derived headline results."""
from pathlib import Path
import os, csv, sys, math, hashlib, subprocess, tempfile, json

def check(ok,label):
    if not ok:
        raise ValueError(label)

def verify():
    subprocess.run([sys.executable,'-B','run.py','verify'],check=True)
    check(Path('runs/baseline/scores.json').exists(),'Missing scores')

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def review(d):
    def read(key):
        with (d/(key+'.csv')).open(encoding='utf8') as f:
            return list(csv.DictReader(f))
    flags=read('eligibility')
    pred=read('predictions')
    s=read('scores')
    a=read('coverage')
    cash=read('cashflows')
    ids={z['Code'] for z in flags if z['Fit']=='OK'}
    check(len(flags)==64 and len(ids)==63 and len(pred)==18*len(ids),'Panel selection')
    check({z['Code'] for z in a}==ids and len(a)==len(ids),'Coverage codes')
    check(len({(z['Code'],z['Target'],z['Cohort']) for z in s})==len(s)==4*len(ids),'Score keys')
    def close(x,y):
        check(math.isclose(float(x),float(y),abs_tol=1e-5,rel_tol=1e-9),'Inconsistent arithmetic')
    for z in s:
        val=[p for p in pred if p['Code']==z['Code'] and (z['Cohort']=='All' or int(p['Age'])<=2)]
        field='Remaining' if z['Target']=='ToAge' else 'NextPaid'
        for m in ['CL','BF']:
            current=sum(float(p[field]) for p in val if p['Method']==m)
            close(current,float(z['Observed'])+float(z[m+'_Net']))
            check(abs(float(z[m+'_Net']))<=float(z[m+'_Abs'])+1e-6,'Sign cancellation')
    valid=[r for r in a if r['SE']!='NA']
    sims=[r for r in a if r['Lower']!='NA']
    for z in valid:
        close(z['Z'],float(z['CL_Net'])/float(z['SE']))
        check((abs(float(z['Z']))<=1.95996398454)==(z['MackHit']=='TRUE'),'Mack range')
    for z in sims:
        check((float(z['Lower'])<=float(z['Observed'])<=float(z['Upper']))==(z['SimHit']=='TRUE'),'Simulated range')
    check(sims and all(z['MackHit']!='NA' for z in sims),'Matched coverage')
    low=sum(float(z['Z'])>1.95996398454 for z in valid)
    high=sum(float(z['Z'])< -1.95996398454 for z in valid)
    hit=len(valid)-low-high
    mh=sum(z['MackHit']=='TRUE' for z in sims)
    sh=sum(z['SimHit']=='TRUE' for z in sims)
    summary=[]
    for target in ['ToAge','Next']:
        for cohort in ['Youngest2','All']:
            rows=[z for z in s if z['Target']==target and z['Cohort']==cohort]
            wins=[sum(z['Closer']==m for z in rows) for m in ['CL','BF','Tie']]
            check(sum(wins)==len(ids),'Win count')
            summary.append([target,cohort,*wins,*[sum(float(z[m+'_Abs']) for z in rows)/1000 for m in ['CL','BF']]])
    with (d/'summary.csv').open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Target','Cohort','CLWins','BFWins','Ties','CLAbsoluteUSDm','BFAbsoluteUSDm'])
        w.writerows(summary)
    cols=['Payment','Extra3','Extra5','Faster']
    totals=[sum(float(z[k]) for z in cash)/1000 for k in cols]
    close(totals[0],totals[3])
    close(totals[0],27.169115805)
    for i,z in enumerate(cash,1):
        for pct in (3,5):
            close(z['Extra'+str(pct)],float(z['Payment'])*(1+pct/100)**i)
    def table(head,lines):
        return '<div><table><tr>'+''.join('<th>'+x+'</th>' for x in head.split('|'))+'</tr>'+''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in line)+'</tr>' for line in lines)+'</table></div>'
    results=table('Payment horizon|Years|CL wins|BF wins|CL error|BF error',
        [['To age 10' if t=='ToAge' else 'Next year','Two youngest' if c=='Youngest2' else 'All nine',u,v,f'{x:.2f}',f'{y:.2f}'] for t,c,u,v,tie,x,y in summary])
    stress=table('Scenario|1998 payments|Through age 10|Change in total',
        [[label,f"{float(cash[0][cols[i]])/1000:.2f}",f"{totals[i]:.2f}",f"{totals[i]-totals[0]:+.2f}"] for i,label in enumerate(['Historical pattern','Extra 3% annually','Extra 5% annually','Faster payments'])])
    html=f"""<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reserve uncertainty across insurers</title><style>
@page{{size:A4;margin:17mm}}body{{font:16px/1.44 Arial,sans-serif;color:#203845;max-width:830px;margin:2em auto;padding:0 1em}}header{{border-top:5px solid #80304a;padding-top:10px;color:#80304a;font-weight:bold}}h1,h2{{font:normal 2.1em/1.1 Georgia,serif;margin:.65em 0 .35em}}h2{{font-size:1.46em;color:#84344b}}div{{overflow:auto}}table{{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse;font-size:.93em;white-space:nowrap}}td,th{{padding:6px;text-align:right;border-bottom:1px solid #ccd4d6}}td:first-child,th:first-child{{text-align:left}}p{{margin:.6em 0}}aside{{border-left:4px solid #167568;padding:10px 14px;background:#eef6f4}}footer{{color:#526670;font-size:.85em;border-top:1px solid #acbabc;padding-top:8px;margin-top:1em}}@media print{{body{{margin:0;padding:0;font-size:10.5pt}}}}</style>
<header>Aws Khalid &nbsp; / &nbsp; Motor reserving &nbsp; / &nbsp; Research note 03</header>
<h1>How reliable were the reserve ranges?</h1>
<aside>Paid Chain Ladder (CL) produced the smaller error for {summary[0][2]} of 63 insurers on the two youngest years through age ten. Only {hit} of {len(valid)} observed totals fell inside the nominal 95% normal ranges based on Mack standard errors. Review uncertainty separately from the choice of point estimate.</aside>
<h2>Forecast accuracy across individual insurers</h2>
{results}
<p>Each win compares the sum of absolute accident-year errors for one insurer. The last two columns sum those errors across insurers in USD millions. Bornhuetter-Ferguson (BF) uses each insurer’s oldest three years to estimate its prior. One of 64 eligible insurers had negative cumulative paid and was excluded from both fits.</p>
<h2>Where the ranges missed</h2>
<p>For the nine immature years combined, {low} observed totals fell below the Mack-based range and {high} above it. The observed inclusion rate was {100*hit/len(valid):.1f}%. Four further insurers lacked supported standard errors under the positive-cell rule. Normality is an extra assumption.</p>
<p>Only {len(sims)} insurers supported the unadjusted scaled-Poisson simulation under the study rules. On these same insurers the central 95% simulation ranges contained {sh} outcomes and the Mack-based ranges contained {mh}. Signed payments, empty development ages and a zero simulated denominator restricted the sample. There is too little evidence here to prefer either range.</p>
<h2>Hastings Mutual cash flow scenarios</h2>
{stress}
<p>USD millions, valued at year-end 1997. Extra inflation compounds from valuation to payment. Moving 20% of later cash flows into 1998 increases that year’s cash requirement by ${(float(cash[0]['Faster'])-float(cash[0]['Payment']))/1000:.2f}m without changing nominal payments through age ten.</p>
<footer>CAS Schedule P · US private passenger auto · Exploratory analysis after scoring. The insurers share one historical period. These results do not establish future coverage, ultimate losses or capital requirements.</footer></html>"""
    (d/'review.html').write_text(html,encoding='utf8')
    print('CL / BF / ties, two youngest through age ten:',*summary[0][2:5])
    print('Mack normal range: inside / below / above:',hit,low,high)
    print('Same subset: simulated hits / normal hits / insurers:',sh,mh,len(sims))
    print('USDm: baseline / 3% / 5% / faster:',*[round(v,3) for v in totals])

def main():
    os.chdir(Path(__file__).resolve().parents[1])
    verify()
    target=Path('runs/panel')
    with tempfile.TemporaryDirectory(dir='runs') as td:
        d=Path(td)
        subprocess.run(['Rscript','--vanilla','panel/study.R',str(d)],check=True)
        review(d)
        verify()
        hashes={'files':{p.name:digest(p) for p in d.iterdir()},
          'sources':{str(p):digest(p) for p in map(Path,['panel/run.py','panel/study.R','panel/README.md','runs/baseline/scores.json'])}}
        (d/'manifest.json').write_text(json.dumps(hashes,sort_keys=True,indent=2)+'\n')
        if target.exists():
            for p in d.iterdir():
                check(digest(target/p.name)==digest(p),'Different prior output preserved: '+p.name)
            print('Panel rebuild matched.')
        else:
            d.rename(target)
    print(target.resolve()/'review.html')
if __name__=='__main__':
    main()
