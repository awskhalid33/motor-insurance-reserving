from pathlib import Path
import csv, hashlib, json, math, os, subprocess, sys, tempfile
from statistics import median, NormalDist

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def verify():
    subprocess.run([sys.executable,'-B','run.py','verify'],check=True)
    f=Path('runs/panel/manifest.json')
    m=json.loads(f.read_text())
    for k,v in m['files'].items():
        check(sha(f.parent/k)==v,'Changed panel output '+k)
    for k,v in m['sources'].items():
        check(sha(Path(k))==v,'Changed panel source '+k)

def read(p):
    with p.open(encoding='utf8') as f:
        return list(csv.DictReader(f))

def one(rows,**kw):
    items=[r for r in rows if all(r[k]==str(v) for k,v in kw.items())]
    check(len(items)==1,'Unexpected lookup '+str(kw))
    return items[0]

def svg(title,h,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{title}" viewBox="0 0 720 {h}" width="720" height="{h}" font-family="Arial,sans-serif" font-size="14" fill="#223844"><title>{title}</title>{body}</svg>'

def label(x,y,t,anchor='start'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}">{t}</text>'

def draw(zs,matched):
    x=lambda z:360+61*z
    boundary=NormalDist().inv_cdf(.975)
    body=f'<rect x="{x(-boundary)}" y="28" width="{122*boundary}" height="108" fill="#e0f1ec"/>'
    for tick in [-4,-boundary,0,boundary,4]:
        a=x(tick)
        body+=f'<path d="M {a} 28 v108" stroke="#9cabad" stroke-dasharray="4 3"/>'
        body+=label(a,154,f'{tick:.2f}' if tick%1 else int(tick),'middle')
    for j,z in enumerate(sorted(zs)):
        y=32+100*j/(len(zs)-1)
        col='#96344d' if abs(z)>boundary else '#12675e'
        body+=f'<circle cx="{x(z):.2f}" cy="{y:.2f}" r="3.25" fill="{col}" stroke="white" stroke-width=".5"/>'
    body+=label(12,17,'Observed above range')+label(360,17,'Inside','middle')+label(708,17,'Observed below range','end')
    dots=svg('Signed errors in Mack standard errors, sorted by insurer result',162,body)
    body=''
    for j,r in enumerate(matched):
        y=8+40*j
        body+=label(0,y+18,r['Cutoff'])
        pos=64
        for field,col in [('Below','#903550'),('Inside','#13675f'),('Above','#536a80')]:
            n=int(r[field])
            body+=f'<rect x="{pos}" y="{y}" width="{n*10}" height="26" fill="{col}"/><g fill="white">'+label(pos+5*n,y+18,n,'middle')+'</g>'
            pos+=10*n
        body+=label(716,y+18,f"{100*int(r['Inside'])/int(r['N']):.1f}%",'end')
    return dots,svg('Observed below, inside and above each range, by valuation year',124,body)

def publish(d):
    w=read(d/'windows.csv')
    rows=read(d/'insurers.csv')
    groups={}
    for r in rows:
        groups.setdefault((r['Cutoff'],r['EndAge']),set()).add(r['Code'])
        check(abs(float(r['Recent'])+float(r['Older'])-float(r['Error']))<1e-5,'Split error')
        check(abs(float(r['Error'])/float(r['SE'])-float(r['Z']))<1e-7,'Standardisation')
        z=float(r['Z'])
        check(r['Side']==('Below' if z>1.959964 else 'Above' if z< -1.959964 else 'Inside'),'Direction')
    common=set.intersection(*groups.values())
    check(len(groups)==4 and len(common)==58,'Matched sets')
    check(all((r['Code'] in common)==(r['Matched']=='TRUE') for r in rows),'Membership')
    for a in w:
        v=[r for r in rows if a['Cutoff']==r['Cutoff'] and a['EndAge']==r['EndAge'] and (a['Sample']=='Available' or r['Code'] in common)]
        check(len(v)==int(a['N']) and len(v)==len(set(r['Code'] for r in v)),'Counts')
        for side in ['Below','Inside','Above']:
            check(sum(r['Side']==side for r in v)==int(a[side]),'Side')
        check(abs(median(float(r['Z']) for r in v)-float(a['MedianZ']))<1e-7,'Median')
    full=[r for r in rows if r['EndAge']=='10']
    low=[r for r in full if r['Side']=='Below']
    recent=sum(float(r['Recent']) for r in low)/1000
    total=sum(float(r['Error']) for r in low)/1000
    repeated=sum(int(r['Below'])>=2 for r in read(d/'repetition.csv'))
    matched=[one(w,Sample='Matched',Cutoff=y,EndAge=8) for y in range(1995,1998)]
    check([(a['Below'],a['Inside'],a['Above']) for a in matched]==[('6','49','3'),('9','48','1'),('12','44','2')],'Reference windows')
    check(len(full)==59 and len(low)==12 and sum(r['Side']=='Inside' for r in full)==45,'Original panel')
    check(all(float(r['Recent'])>0 for r in low) and repeated==7,'Attribution')
    dots,bars=draw([float(r['Z']) for r in full],matched)
    for k,s in [('errors',dots),('windows',bars)]:
        (d/(k+'.svg')).write_text(s,encoding='utf8')
    cf=read(Path('runs/panel/cashflows.csv'))
    base=read(Path('runs/baseline/summary.csv'))
    def amount(method,key):
        return float(one(base,Book='Case',Cohort='All',Cutoff=1997,Target='ToAge',Method=method)[key])/1000
    cl,bf,actual=amount('CL','Forecast'),amount('BF','Forecast'),amount('CL','Observed')
    totals=[sum(float(r[k]) for r in cf)/1000 for k in ['Payment','Extra3','Extra5','Faster']]
    check(abs(cl-totals[0])<1e-6 and abs(cl-totals[3])<1e-6,'Cash totals')
    first=[float(cf[0][k])/1000 for k in ['Payment','Extra3','Extra5','Faster']]
    labels=['Original pattern','Additional 3% annual inflation','Additional 5% annual inflation','Earlier settlement']
    stress=''.join(f'<tr><td>{name}</td><td>{a:.2f}</td><td>{b:.2f}</td></tr>' for name,a,b in zip(labels,first,totals))
    shift=first[3]-first[0]
    text=Path('monitor/committee.tpl').read_text(encoding='utf8').format(**locals())
    (d/'committee.html').write_text(text,encoding='utf8')
    print('Matched insurers:',len(common),' | observed below:',[r['Below'] for r in matched])
    print('Repeated low outcomes:',repeated,' | 1997 youngest contribution: %.2f of %.2f USDm'%(recent,total))

def main():
    os.chdir(Path(__file__).resolve().parents[1])
    verify()
    dest=Path('runs/monitor')
    with tempfile.TemporaryDirectory(dir='runs') as t:
        d=Path(t)
        subprocess.run(['Rscript','--vanilla','monitor/study.R',str(d)],check=True)
        publish(d)
        verify()
        files={p.name:sha(p) for p in d.iterdir()}
        sources={str(p):sha(p) for p in [Path('runs/panel/manifest.json')]+[Path('monitor')/n for n in ['study.R','run.py','README.md','committee.tpl']]}
        (d/'manifest.json').write_text(json.dumps(dict(files=files,sources=sources),sort_keys=True,indent=2)+'\n')
        if dest.exists():
            for p in d.iterdir():
                check(sha(dest/p.name)==sha(p),'Preserved differing output '+p.name)
            print('Monitoring rebuild matched.')
        else:
            d.rename(dest)
    print((dest/'committee.html').resolve())
if __name__=='__main__':
    main()
