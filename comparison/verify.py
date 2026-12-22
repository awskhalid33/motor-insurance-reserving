"""Recompute eligibility, five estimators and all 1997 sensitivities from source."""
from pathlib import Path
from statistics import median, NormalDist
from math import comb, sqrt, prod, isclose
import csv
import subprocess
import tempfile
import sys


def check(test, why):
    if not test:
        raise ValueError(why)


def read(path):
    with path.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))


def table(name, keys):
    rows = read(folder/(name+'.csv'))
    data = {tuple(r[k] for k in keys.split()):r for r in rows}
    check(len(data)==len(rows),name+' duplicate key')
    return data


def compare(row, **fields):
    for k,v in fields.items():
        ok = row[k]==v if isinstance(v,str) else isclose(float(row[k]),v,rel_tol=1e-10,abs_tol=1e-6)
        check(ok, f"{k} mismatch for {row}: expected {v}")


folder = Path(sys.argv[1] if len(sys.argv)>1 else 'runs/comparison')
with tempfile.TemporaryDirectory() as tmp:
    script = Path(tmp)/'decode.R'
    out = Path(tmp)/'source.csv'
    script.write_text("""load("data/raw/ppauto.rda")
write.csv(as.data.frame(ppauto),commandArgs(TRUE)[1],row.names=FALSE)
""")
    subprocess.run(['Rscript','--vanilla',str(script),str(out)],check=True)
    raw = read(out)
data = {(r['GroupCode'],int(r['AccidentYear']),int(r['Lag'])):r for r in raw}
check(len(data)==len(raw)==14600,'Source keys')
ids = {r['GroupCode'] for r in raw if r['Single']=='1'}
members = table('membership','Code')
ay = table('by_year','Year Code AY')
scores = table('scores','Year Code Cohort Method')
summary = table('summary','Year Cohort Method')
sens = table('sensitivity','Cohort Rule')
methods = ('CL','BF','Cape','ReportedCL','PaidBridge')
count = len(ay)
for year in range(1995,1998):
    n = year-1987
    panel = {}
    premiums = {}
    signed = set()
    for c in sorted(ids,key=int):
        rows = [[data[c,y,k] for k in range(1,year-y+2)] for y in range(1988,year+1)]
        ep = [float(r[0]['NetEP']) for r in rows]
        if min(ep)<=0:
            continue
        paid = [[float(x['CumulativePaid']) for x in r] for r in rows]
        reported = [[float(x['CumulativeIncurred'])-float(x['IBNR']) for x in r] for r in rows]
        if min(map(min,paid))<0:
            continue
        if min(map(min,reported))<0:
            signed.add(c)
        def develop(t):
            links = []
            for d in range(1,n):
                a,b = [sum(r[j] for r in t if len(r)>d) for j in (d-1,d)]
                if min(a,b)<=0:
                    return None
                links.append(b/a)
            return [prod(links[len(r)-1:]) for r in t]
        f = develop(paid)
        if f is None:
            continue
        h = develop(reported)
        if year==1997 and c=='14176':
            case = paid
        u = [r[-1]*k for r,k in zip(paid,f)]
        prior = sum(u[:3])/sum(ep[:3])
        premiums[c] = sum(ep)
        cape = sum(r[-1] for r in paid)/sum(e/k for e,k in zip(ep,f))
        panel[c] = []
        for i in range(1,n):
            y = 1988+i
            opening = paid[i][-1]
            unpaid = 1-1/f[i]
            end = reported[i][-1]*h[i]
            estimates = dict(CL=u[i]-opening,BF=ep[i]*prior*unpaid,Cape=ep[i]*cape*unpaid,
                             ReportedCL=end-opening,PaidBridge=end*unpaid)
            obs = data[c,y,n]
            cash = float(obs['CumulativePaid'])-opening
            balance = float(obs['CumulativeIncurred'])-float(obs['IBNR'])-opening-cash
            compare(ay.pop((str(year),c,str(y))), **estimates,Observed=cash,TerminalCase=balance,
                    Paid=opening,Reported=reported[i][-1],Prior=prior,CapeRatio=cape,ReportedEnd=end)
            panel[c].append((estimates,cash,balance))
    biggest = sorted(panel,key=lambda c:(-premiums[c],int(c)))[:5]
    if year==1997:
        check(biggest==['14176','11231','18163','33499','13889'],'Top five changed')
        for c in panel:
            compare(members.pop((c,)),Premium=premiums[c],Excluded=str(c in biggest).upper())
    for cohort in ['All','Youngest2']:
        book = {c:(r if cohort=='All' else r[-2:]) for c,r in panel.items()}
        errors = {}
        for m in methods:
            results = {}
            for c,records in book.items():
                obs = sum(x for _,x,_ in records)
                forecast = sum(f[m] for f,_,_ in records)
                absolute = sum(abs(f[m]-x) for f,x,_ in records)
                results[c] = absolute, forecast, forecast-obs
                if m=='CL':
                    errors[c] = absolute
                compare(scores.pop((str(year),c,cohort,m)),Forecast=forecast,Observed=obs,
                        Net=forecast-obs,Absolute=absolute,AgainstCL=errors[c]-absolute)
            gap = [errors[c]-results[c][0] for c in book]
            compare(summary.pop((str(year),cohort,m)),N=len(book),Wins=sum(g>1e-7 for g in gap),
                    Ties=sum(abs(g)<=1e-7 for g in gap),Absolute=sum(v[0] for v in results.values())/1000,
                    Net=sum(v[2] for v in results.values())/1000,HastingsAbs=results['14176'][0]/1000,
                    HastingsForecast=results['14176'][1]/1000)
        if year!=1997:
            continue
        for rule in ('Original','ExcludeTop5','AbsoluteNet','NonnegativeReported','ReportedEndpoint'):
            keep = set(book)-set({'ExcludeTop5':biggest,'NonnegativeReported':signed}.get(rule,[]))
            def loss(c,m):
                e = [f[m]-x-(b if rule=='ReportedEndpoint' else 0) for f,x,b in book[c]]
                return abs(sum(e)) if rule=='AbsoluteNet' else sum(map(abs,e))
            gaps = [loss(c,'CL')-loss(c,'ReportedCL') for c in keep]
            compare(sens.pop((cohort,rule)),N=len(keep),ReportedWins=sum(g>1e-7 for g in gaps),
                    PaidUSDm=sum(loss(c,'CL') for c in keep)/1000,
                    ReportedUSDm=sum(loss(c,'ReportedCL') for c in keep)/1000,
                    TerminalCaseUSDm=sum(b for c in keep for _,_,b in book[c])/1000,
                    MinGapUSDm=(sum(gaps)-max(gaps))/1000)
check(not any([members,ay,scores,summary,sens]),'Unexpected comparison rows')
cal = table('calendar','Calendar')
adj = table('adjacent','Age')
links = [[r[k]/r[k-1] for r in case if len(r)>k] for k in range(1,10)]
for i in range(1,10):
    signs = [links[k][i-1-k]-median(links[k]) for k in range(i)]
    a,b = sum(x>0 for x in signs),sum(x<0 for x in signs)
    n = a+b
    dist = [(min(k,n-k),comb(n,k)/2**n) for k in range(n+1)]
    mu = sum(k*p for k,p in dist)
    compare(cal.pop((str(1988+i),)),High=a,Low=b,Neutral=i-n,Z=min(a,b),Expected=mu,
            Variance=sum(p*k*k for k,p in dist)-mu**2)
for k in range(1,8):
    n = len(links[k])
    a,b = links[k-1][:n],links[k]
    d = sum((sorted(a).index(x)-sorted(b).index(y))**2 for x,y in zip(a,b))
    compare(adj.pop((str(k+1),)),Pairs=n,Weight=n-1,Spearman=1-6*d/(n**3-n))
check(not cal and not adj,'Unexpected diagnostics')
diag = [data['14176',y,1998-y] for y in range(1988,1998)]
posted, = {float(r['Reserve1997']) for r in diag}
balances = [float(r['CumulativeIncurred'])-float(r['CumulativePaid']) for r in diag]
rec, = read(folder/'reconciliation.csv')
compare(rec,Posted=posted,Diagonal=sum(balances),Mature=balances[0],
        Immature=sum(balances[1:]),Unallocated=posted-sum(balances))
print('Independent checks passed:',count,'accident-year rows, 1930 scores, 30 summaries, 10 sensitivities and diagnostics.')
print('Excluded by premium:',', '.join(biggest),'| 58 retained in both cohorts.')
