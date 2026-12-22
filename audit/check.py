"""Independent arithmetic audit of the paid panel. Run from the repository root.

Run python3 audit/check.py after the panel and monitoring rebuilds.
R decodes the pinned CAS square. Python reconstructs the paid factors,
the prior from the oldest three projected years, the two forecast horizons,
Mack prediction errors and monitoring classifications. Monetary checks
allow 1e-6 source units absolute or 1e-10 relative rounding tolerance.

runs/audit/influence.csv is exploratory. Original adds absolute errors by
accident year. ExcludeTop5 removes the five largest entities by total
1988 to 1997 net earned premium. AbsoluteNet takes the absolute value
after summing signed errors within each insurer. Reduction is relative
to BF. The last two columns bound BF minus CL total error after omitting
each remaining insurer in turn. Positive gaps favour CL. No refitting is
needed because forecasts were fitted separately. The 58 after exclusion
are selected differently from the matched monitoring sample of equal size.

This checks arithmetic conditional on the study rules. It cannot validate
those assumptions, establish independence or replicate bootstrap draws."""
import csv
import hashlib
import json
import math
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

RUN = Path('runs')
WINDOWS = [(1995, 8), (1996, 8), (1997, 8), (1997, 10)]
LIMIT = statistics.NormalDist().inv_cdf(.975)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    raw = Path('data/raw/ppauto.rda')
    require(digest(raw) == '1a5ce233d0f587ae35bb596e31dfdb5f183b8705885f7b07dd06f74aa38eee45', 'Source differs')
    subprocess.run([sys.executable, 'run.py', 'verify'], check=True)
    for name in ('panel', 'monitor'):
        folder = RUN/name
        obj = json.loads((folder/'manifest.json').read_text())
        for section, root in [('sources', Path('.')), ('files', folder)]:
            for file, expected in obj[section].items():
                require(digest(root/file) == expected, 'Changed '+file)


def read(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.DictReader(f))


def index(name, fields):
    rows = read(RUN/(name+'.csv'))
    keyed = {tuple(r[k] for k in fields.split()): r for r in rows}
    require(len(keyed) == len(rows), 'Duplicate in '+name)
    return keyed


def match(row, **expected):
    for field, value in expected.items():
        actual = row[field]
        if isinstance(value, str):
            ok = actual == value
        else:
            ok = math.isclose(float(actual), value, abs_tol=1e-6, rel_tol=1e-10)
        require(ok, f'{field} for {row.get("Code", "summary")} was {actual}, expected {value}')


def source():
    # R only decodes the source file. No model code is sourced.
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder)/'extract.R'
        out = Path(folder)/'paid.csv'
        script.write_text("""load("data/raw/ppauto.rda")
d <- as.data.frame(ppauto)
write.csv(d[c("GroupCode","AccidentYear","Lag","Single","NetEP","CumulativePaid")],
          commandArgs(TRUE)[1],row.names=FALSE)
""")
        subprocess.run(['Rscript', '--vanilla', str(script), str(out)], check=True)
        raw = read(out)
    data = {}
    for r in raw:
        key = r['GroupCode'], int(r['AccidentYear']), int(r['Lag'])
        require(key not in data, 'Duplicate source')
        data[key] = int(r['Single']), float(r['NetEP']), float(r['CumulativePaid'])
    require(len(data) == 14600, 'Unexpected square')
    return data


def fit(rows):
    # Ascending current age. Rows contain only amounts visible at valuation.
    n = len(rows)
    ratios, sums, variances = {}, {}, {}
    positive = min(x for row in rows.values() for x in row) > 0
    for k in range(1, n):
        pairs = [(row[k-1], row[k]) for row in rows.values() if len(row) > k]
        sums[k] = sum(x for x, y in pairs)
        ratios[k] = sum(y for x, y in pairs)/sums[k]
        if positive and len(pairs) > 1:
            variances[k] = sum((y-ratios[k]*x)**2/x for x, y in pairs)/(len(pairs)-1)
    if positive:
        a, b = variances[n-3], variances[n-2]
        variances[n-1] = min(a, b, b*b/a) if a else 0
    fraction = {n: 1.0}
    for k in reversed(range(1, n)):
        fraction[k] = fraction[k+1]/ratios[k]
    # Sum individual mean square errors and explicit pairwise covariances.
    mse, ult = 0.0, {}
    for k, row in rows.items():
        ult[k] = row[-1]/fraction[k]
    if positive:
        for d in range(1, n):
            w = variances[d]/ratios[d]**2
            for i in range(1, d+1):
                mse += w*ult[i]**2*(1/(ult[i]*fraction[d])+1/sums[d])
                for j in range(1, i):
                    mse += 2*w*ult[i]*ult[j]/sums[d]
    return fraction, ult, math.sqrt(mse)


def rebuild(data):
    panel = {}
    windows = {}
    ids = sorted({k[0] for k in data})
    for year, n in WINDOWS:
        current = {}
        for code in ids:
            years = {k: year+1-k for k in range(1, n+1)}
            ep = {k: data[code, y, 1][1] for k, y in years.items()}
            if min(ep.values()) <= 0 or not data[code, year, 1][0]:
                continue
            paid = {k: [data[code, y, d][2] for d in range(1, k+1)] for k, y in years.items()}
            low = min(min(r) for r in paid.values())
            if low < 0 or (n == 8 and low == 0):
                continue
            p, ult, se = fit(paid)
            prior = sum(ult[k] for k in (n,n-1,n-2))/sum(ep[k] for k in (n,n-1,n-2))
            predictions = {}
            for k in range(1, n):
                start = paid[k][-1]
                for target, d in [('Next', k+1), ('ToAge', n)]:
                    cl = ult[k]*p[d]-start
                    bf = ep[k]*prior*(p[d]-p[k])
                    obs = data[code, years[k], d][2]-start
                    predictions[target, k] = (cl, bf, obs)
            if n == 10:
                panel[code] = (predictions, sum(ep.values()), se)
            if se > 0:
                vals = [predictions['ToAge', k] for k in range(1,n)]
                errs = [a-c for a,b,c in vals]
                z = sum(errs)/se
                side = 'Below' if z > LIMIT else 'Above' if z < -LIMIT else 'Inside'
                current[code] = dict(SE=se, Forecast=sum(v[0] for v in vals),
                                     Observed=sum(v[2] for v in vals), Error=sum(errs),
                                     Recent=sum(errs[:2]), Older=sum(errs[2:]), Z=z, Side=side)
        windows[year,n] = current
    return panel, windows


def check_windows(windows):
    insurers = index('monitor/insurers', 'Cutoff EndAge Code')
    summary = index('monitor/windows', 'Sample Cutoff EndAge')
    repeated = index('monitor/repetition', 'Code')
    common = set.intersection(*(set(d) for d in windows.values()))
    for (year,n), entries in windows.items():
        for code, row in entries.items():
            match(insurers.pop((str(year),str(n),code)), **row,
                  Matched='TRUE' if code in common else 'FALSE')
        for sample, ids in [('Matched', sorted(common)), ('Available', list(entries))]:
            group = [entries[c] for c in ids]
            sides = [r['Side'] for r in group]
            match(summary.pop((sample,str(year),str(n))), N=len(ids),
                  Below=sides.count('Below'), Inside=sides.count('Inside'), Above=sides.count('Above'),
                  Net=sum(r['Error'] for r in group), MedianZ=statistics.median(r['Z'] for r in group))
    for c in common:
        group = [windows[w][c] for w in WINDOWS if w[1]==8]
        match(repeated.pop((c,)), Below=sum(r['Side']=='Below' for r in group),
              Above=sum(r['Side']=='Above' for r in group), Over=sum(r['Error']>0 for r in group))
    require(not (insurers or summary or repeated), 'Unexpected monitoring entries')
    print('Verified', sum(map(len,windows.values())), 'insurer windows and',len(common),'matched histories')


def check_panel(panel):
    preds = index('panel/predictions', 'Code AY Method')
    scores = index('panel/scores', 'Code Target Cohort')
    total = index('panel/summary', 'Target Cohort')
    ranges = index('panel/ranges', 'Code')
    require(len(panel)==63, 'Unexpected panel')
    for code, (pred, premium, se) in panel.items():
        match(ranges.pop((code,)), SE=se or 'NA')
        for k in range(1,10):
            for i, method in enumerate(['CL','BF']):
                match(preds.pop((code,str(1998-k),method)), NextPaid=pred['Next',k][i],
                      Remaining=pred['ToAge',k][i])
    output = []
    biggest = sorted(panel, key=lambda c: (-panel[c][1],int(c)))
    for target in ['ToAge','Next']:
        for cohort, ages in [('Youngest2',range(1,3)),('All',range(1,10))]:
            results = {}
            for c, (pred, premium, se) in panel.items():
                rows = [pred[target,k] for k in ages]
                errs = [[r[i]-r[2] for r in rows] for i in (0,1)]
                a,b = [sum(map(abs,e)) for e in errs]
                u,v = map(sum,errs)
                closer = 'Tie' if abs(a-b)<1e-7 else 'CL' if a<b else 'BF'
                match(scores.pop((c,target,cohort)), CL_Abs=a, BF_Abs=b, CL_Net=u, BF_Net=v,
                      Observed=sum(r[2] for r in rows), Closer=closer)
                results[c] = a,b,abs(u),abs(v)
            for label, group, j in [('Original',biggest,0),('ExcludeTop5',biggest[5:],0),
                                    ('AbsoluteNet',biggest,2)]:
                a,b = [sum(results[c][i] for c in group)/1000 for i in (j,j+1)]
                gaps = [(results[c][j+1]-results[c][j])/1000 for c in group]
                wins = sum(g>1e-10 for g in gaps)
                losses = sum(g< -1e-10 for g in gaps)
                if label=='Original':
                    match(total.pop((target,cohort)),CLAbsoluteUSDm=a,BFAbsoluteUSDm=b,
                          CLWins=wins,BFWins=losses,Ties=len(group)-wins-losses)
                output.append(dict(Target=target,Cohort=cohort,Basis=label,N=len(group),
                                   CLWins=wins,BFWins=losses,CL_USDm=a,BF_USDm=b,
                                   ReductionPct=100*(1-a/b),MinGapAfterOneRemovalUSDm=b-a-max(gaps),
                                   MaxGapAfterOneRemovalUSDm=b-a-min(gaps)))
    require(not (preds or scores or total or ranges), 'Unexpected panel rows')
    print('Verified 1,134 forecasts, 252 insurer scores and 63 Mack availability or SE entries')
    return output


def compare_influence(previous, rebuilt):
    """Allow numeric round-off only in continuous fields of the influence table."""
    with previous.open(encoding='utf8', newline='') as old, rebuilt.open(encoding='utf8', newline='') as new:
        a, b = list(csv.reader(old)), list(csv.reader(new))
    require(len(a)==len(b) and len(b)>1 and a[0]==b[0], 'Influence header or row count changed')
    for i,(x,y) in enumerate(zip(a[1:],b[1:]),2):
        require(len(x)==len(y)==len(b[0]) and x[:6]==y[:6], f'Influence labels or counts differ at row {i}')
        for name,u,v in zip(b[0][6:],x[6:],y[6:]):
            left,right = float(u),float(v)
            require(math.isfinite(left) and math.isfinite(right) and
                    math.isclose(left,right,abs_tol=1e-7,rel_tol=1e-10),
                    f'Influence mismatch at row {i}, {name}. Existing file preserved.')


def main():
    require(sys.argv[1:] in ([],['--install']), 'Expected --install or no arguments')
    root = Path.cwd()
    require((root/'runs/monitor/manifest.json').is_file(), 'Run from the project root after rebuilding monitoring')
    for p in ['audit','runs','runs/audit','audit/check.py','runs/audit/influence.csv']:
        require(not Path(p).is_symlink(), 'Unexpected symlink '+p)
    verify()
    panel, windows = rebuild(source())
    check_windows(windows)
    rows = check_panel(panel)
    if '--install' in sys.argv:
        target = Path('audit/check.py')
        code = Path(__file__).read_bytes()
        require(not target.exists() or target.read_bytes()==code, 'Preserved existing audit/check.py')
    out = RUN/'audit/influence.csv'
    with tempfile.TemporaryDirectory(dir=RUN) as td:
        temp = Path(td)/'influence.csv'
        with temp.open('w',newline='') as f:
            writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
        if out.exists():
            compare_influence(out,temp)
            print('Audit rebuild matched within tolerance.')
        else:
            out.parent.mkdir(exist_ok=True)
            with out.open('xb') as f:
                f.write(temp.read_bytes())
    if '--install' in sys.argv and not target.exists():
        target.parent.mkdir(exist_ok=True)
        with target.open('xb') as f:
            f.write(code)
    for r in rows[:3]:
        print('{Basis}: CL wins {CLWins}/{N}, CL {CL_USDm:.3f}, BF {BF_USDm:.3f} USDm, reduction {ReductionPct:.2f}%'.format(**r))
    print('Audit passed.',out)


if __name__ == '__main__':
    main()
