"""Post-baseline diagnostics. No external packages."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import os
import tempfile
import shutil

def require(ok, reason):
    if not ok:
        raise SystemExit(reason)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def verify():
    subprocess.run([sys.executable,'-B','run.py','verify'],check=True)
    require(Path('runs/baseline/scores.json').is_file(),'Missing baseline scores')

def build(d):
    subprocess.run(['Rscript','--vanilla','supplement/study.R',str(d)],check=True)
    def read(key,count):
        with (d/(key+'.csv')).open() as f:
            data=list(csv.DictReader(f))
        require(len(data)==count,key+' count')
        return data
    def case(key,count):
        return [r for r in read(key,count) if r['Cutoff']=='1997' and r['Book']=='Case']
    sim=read('simulation',2)
    stress=case('stress',18)
    bridge=case('bridge',48)
    links=case('stability',48)
    res=read('residuals',55)
    cal=read('calendar',10)
    treat=read('adjustment',3)
    require(all(int(t['Draws'])==10000 and float(t['P025'])<float(t['Median'])<float(t['P975'])
                for t in sim),'Unexpected bootstrap')
    require(abs(float(sim[0]['Observed'])-22632)<.001 and abs(float(sim[1]['Observed'])-18863)<.001,'Scope')
    require(abs(float(stress[0]['AllRemaining'])-27169.115805)<.001,'Baseline amount')
    require(sum(r['Adjusted']=='NA' for r in res)==2,'Leverage check')
    require(links[-1]['OmitLow']=='NA' and int(links[-1]['Pairs'])==1,'Final link')
    require(abs(sum(float(z['Difference']) for z in cal))<.001,'Calendar reconciliation')
    require(abs(float(treat[1]['Change'])-4.05388)<.001,'Timing check')
    def m(x): return f'{float(x)/1000:.2f}'
    def table(labels,rows):
        return '<div><table><thead><tr>'+''.join(f'<th>{v}</th>' for v in labels.split('|'))+'</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'
    def bars():
        lines=[]
        for r in cal:
            a=float(r['Difference'])/1000
            length=abs(a)*24
            left=50 if a>=0 else 50-length
            lines.append(f'<section>{r["Calendar"]}<span><i style="left:{left}%;width:{length}%;background:{"#167569" if a>=0 else "#923c57"}"></i></span><b>{a:+.2f}</b></section>')
        return ''.join(lines)
    html="""<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Motor reserving | Payment diagnostics</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eff2f1;color:#203845;font:16px/1.5 Arial,sans-serif}main{max-width:860px;margin:20px auto;padding:clamp(16px,5vw,54px);background:white;border-top:6px solid #82374f}
small,h2{color:#82374f}small{letter-spacing:1px}h1,h2{font:normal 2.3em/1.1 Georgia,serif;margin:.6em 0 .45em}h2{font-size:1.55em;margin-top:1em}
aside{border-left:4px solid #167569;padding:12px;background:#edf6f3}div{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:.92em}td,th{text-align:right;padding:.45em;border-bottom:1px solid #ccd5d8}td:first-child,th:first-child{text-align:left}section{display:flex;align-items:center;gap:14px;font-size:.9em}span{flex:1;height:14px;background:linear-gradient(to right,#f3f5f6 49.8%,#7b8c91 50%,#f3f5f6 50.2%);position:relative}i{position:absolute;height:100%}section b{width:56px;text-align:right}footer{font-size:.84em;color:#52636d;border-top:1px solid #999;padding-top:1em}article{break-inside:avoid}
@media print{body{font-size:10pt}main{margin:0;padding:0}article+article{break-before:page}*{print-color-adjust:exact;-webkit-print-color-adjust:exact}}
</style><main><article><small>AWS KHALID &nbsp; / &nbsp; MOTOR RESERVING &nbsp; / &nbsp; RESEARCH NOTE 02</small>
<h1>What drove the overestimate?</h1>
<aside>Hastings Mutual, 31 December 1997. The development window mattered more than the single negative payment. Retain the original signed payments and investigate the stability of the settlement pattern.</aside>
<p>Amounts are USD millions unless stated. Comparisons use payments through development age ten. These exploratory checks followed the historical backtest.</p>"""
    html+=f"""<h2>How the two methods differed</h2>"""
    html+=table('Year|Expected paid|Actual paid|CL error|BF less CL|BF error',
        [[z['AY'],f"{float(z['ExpectedPaidShare']):.1%}",f"{float(z['RealisedPaidShare']):.1%}",m(z['CLError']),m(z['BFMinusCL']),m(z['BFError'])] for z in bridge[-2:]])
    html+='''<p>For 1997, a larger share of the eventual age-ten amount had already been paid than the model assumed. Chain Ladder (CL) therefore overstated future payments. The older years used for the Bornhuetter-Ferguson (BF) prior implied higher losses again. The two columns of differences add to the BF error before rounding.</p><h2>Development window</h2>'''
    html+=table('Matched years per link|All immature years|Youngest two',[[z['Window'],m(z['AllRemaining']),m(z['Youngest2'])] for z in stress]+[['Observed','22.63','18.86']])
    html+=f"""<p>Using up to three recent pairs reduces the projection by ${m(-float(stress[-1]['Change']))}m, but the estimate still exceeds later payments. The last link has a single pair under every window. Choosing the best window now would use hindsight.</p><h2>The negative payment</h2>
<p>The 1989 accident year recorded $6,000 at age eight and −$1,000 at age nine. Moving the reduction into age eight keeps total paid unchanged and raises projected payments by ${float(treat[1]['Change'])*1000:,.0f}. Simply replacing the negative with zero raises the projection by ${float(treat[2]['Change'])*1000:,.0f} and changes paid to date.</p></article>
<article><h2>Calendar-year payments relative to the fitted model</h2><p>Observed less fitted payments, USD millions. The timing sensitivity allows a non-negative incremental model. Bars to the right indicate higher payments than fitted.</p>"""
    html+=bars()
    html+='''<p>The difference changes from positive in 1995 and 1996 to negative in 1997. The diagonals contain different numbers of observations. These residuals warrant review of timing and mix before attributing a trend to calendar year.</p><h2>10,000 simulated payment outcomes</h2>'''
    html+=table('Accident years|Observed|Mean|2.5th pct.|97.5th pct.|Below observed',[[label,m(z['Observed']),m(z['Mean']),m(z['P025']),m(z['P975']),z['PercentBelowObserved']+'%'] for label,z in zip(['1989–1997','1996–1997'],sim)])
    html+='''<p>Observed payments fall near the lower end of both ranges. The simulation refits development factors on each simulated history and adds future payment variability. It assumes independent scaled Poisson increments and a common dispersion. The model cannot generate recoveries or common calendar shocks.</p><aside>Use these ranges to assess sensitivity. One realised history cannot establish coverage or support a capital requirement.</aside><p>For method details see supplement/README.md. The original signed triangle and frozen forecasts remain unchanged.</p><footer>CAS Schedule P · US private passenger auto · December 2026</footer></article></main></html>'''
    (d/'review.html').write_text(html,encoding='utf8')
    paths=list(d.glob('*.csv'))+[d/'review.html',d/'session.txt']
    manifest={'outputs':{p.name:digest(p) for p in paths},
      'sources':{str(p):digest(p) for p in map(Path,['runs/baseline/scores.json','supplement/run.py','supplement/study.R','supplement/README.md'])},
      'R':'See session.txt'}
    (d/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')

def main():
    os.chdir(Path(__file__).resolve().parents[1])
    verify()
    target=Path('runs/diagnostics')
    with tempfile.TemporaryDirectory(dir='runs') as td:
        d=Path(td)
        build(d)
        verify()
        if target.exists():
            for p in d.iterdir():
                require((target/p.name).is_file() and digest(p)==digest(target/p.name),'Different existing output preserved: '+p.name)
            print('Rebuild matches existing diagnostics.')
        else:
            d.rename(target)
    print('Verified',target.resolve()/'review.html')

if __name__=='__main__':
    main()
