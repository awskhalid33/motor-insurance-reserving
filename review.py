"""Independent post-scoring arithmetic check and standalone review."""
import csv
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from run import ensure, r, digest, SOURCE, PIN, verify

def read(path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

def close(x,y):
    ensure(math.isclose(float(x),float(y),abs_tol=1e-6,rel_tol=1e-10),
           f'Arithmetic disagreement: {x} vs {y}')

def audit(dest):
    verify(dest)
    ensure(digest(SOURCE.read_bytes())==PIN, 'Wrong data')
    with tempfile.TemporaryDirectory() as folder:
        pp = Path(folder)/'check.csv'
        r('scripts/export.R',str(pp))
        rows = read(pp)
    paid = {(int(z['GroupCode']),int(z['AccidentYear']),int(z['Lag'])):
            float(z['CumulativePaid']) for z in rows}
    ep = {(int(z['GroupCode']),int(z['AccidentYear'])):float(z['NetEP'])
          for z in rows if z['Lag']=='1' and z['Single']=='1'}
    forecasts, outcomes, summary, members, diag = (read(dest/(k+'.csv')) for k in
        ('forecast','by_year','summary','members','diagnostics'))
    ensure((len(forecasts),len(outcomes),len(summary))==(216,384,96),'Row counts')
    for date in (1995,1996,1997):
        years = range(1988,date+1)
        n = len(years)
        ids = {g for g,a in ep if a==date}
        ranking = sorted((g for g in ids if min(ep[g,a] for a in years)>0),
                         key=lambda g:(-sum(ep[g,a] for a in years),g))
        for name, codes in [('Case',ranking[:1]),('Peers',ranking[1:])]:
            def get(table):
                return [z for z in table if int(z['Cutoff'])==date and z['Book']==name]
            ensure(sorted(int(z['GroupCode']) for z in get(members))==sorted(codes),'Membership')
            def c(a,k):
                return sum(paid[g,a,k] for g in codes)
            def premium(a):
                return sum(ep[g,a] for g in codes)
            factors, weights, sigma = {}, {}, {}
            supported = True
            for k in range(1,n):
                pairs = [(c(a,k),c(a,k+1)) for a in range(1988,date-k+1)]
                weights[k] = sum(x for x,y in pairs)
                factors[k] = sum(y for x,y in pairs)/weights[k]
                if any(x==0 for x,y in pairs):
                    supported=False
                if supported and len(pairs)>1:
                    sigma[k] = sum((y-x*factors[k])**2/x for x,y in pairs)/(len(pairs)-1)
            if supported:
                a0,b0 = sigma[n-3],sigma[n-2]
                sigma[n-1]=min(a0,b0,b0*b0/a0) if a0 else 0
            def develop(a):
                val = c(a,date-a+1)
                for k in range(date-a+1,n):
                    val *= factors[k]
                return val
            prior = sum(map(develop,years[:3]))/sum(map(premium,years[:3]))
            close(get(diag)[0]['Prior'],prior)
            # Alternate recursion for Mack MSEP of the aggregate.
            if supported:
                amount = variance = 0
                for k in range(1,n):
                    amount += c(date-k+1,k)
                    variance = variance*factors[k]**2+sigma[k]*(amount+amount**2/weights[k])
                    amount *= factors[k]
                close(get(diag)[0]['CLTotalSE'],math.sqrt(variance))
            else:
                ensure(get(diag)[0]['CLTotalSE']=='NA','Unsupported Mack')
            forecast = {}
            for z in get(forecasts):
                a,m = int(z['AY']),z['Method']
                age = date-a+1
                opening = c(a,age)
                close(z['Paid'],opening)
                close(z['Premium'],premium(a))
                if m=='CL':
                    remaining = develop(a)-opening
                    step = opening*(factors.get(age,1)-1)
                else:
                    expected = prior*premium(a)*{'BF':1,'BF_high':1.1,'BF_low':.9}[m]
                    increments = [expected*(factors[k]-1)/math.prod(factors[j] for j in range(k,n))
                                  for k in range(age,n)]
                    remaining = sum(increments)
                    step = increments[0] if increments else 0
                close(z['Remaining'],remaining)
                close(z['NextPaid'],step)
                forecast[a,m,'Next']=step
                forecast[a,m,'ToAge']=remaining
            for z in get(outcomes):
                a,m,t = int(z['AY']),z['Method'],z['Target']
                obs = c(a,date-a+2 if t=='Next' else n)-c(a,date-a+1)
                close(z['Observed'],obs)
                close(z['Error'],forecast[a,m,t]-obs)
            for z in get(summary):
                ages = years[-2:] if z['Cohort']=='Youngest2' else years[1:]
                errors=[]
                for a in ages:
                    obs = c(a,date-a+2 if z['Target']=='Next' else n)-c(a,date-a+1)
                    errors.append(forecast[a,z['Method'],z['Target']]-obs)
                close(z['SumAbsolute'],sum(map(abs,errors)))
                close(z['Error'],sum(errors))
                close(z['AbsoluteNet'],abs(sum(errors)))
    print('Independent check passed: 216 projections, 384 scored rows, 96 summaries and Mack totals.')
    return forecasts, outcomes, summary, diag

def main():
    name=sys.argv[1] if len(sys.argv)==2 else 'baseline'
    subprocess.run([sys.executable,'run.py','verify','--name',name],check=True)
    dest=Path('runs')/name
    ensure((dest/'scores.json').is_file(),'Score before review')
    data=audit(dest)
    from report import render
    target=dest/'review.html'
    html=render(*data)
    if target.exists():
        ensure(target.read_text(encoding='utf8')==html,'Existing report differs. Use a new run.')
    else:
        target.write_text(html,encoding='utf8')
    print('Report',target.resolve())

if __name__=='__main__':
    main()
