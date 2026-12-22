"""Rebuild the exploratory study and compare its results without replacing prior runs."""
import csv
import math
import subprocess
import sys
import tempfile
from pathlib import Path


def check(ok, message):
    if not ok:
        raise ValueError(message)


def rows(path):
    with path.open(encoding='utf8', newline='') as f:
        return list(csv.reader(f))


def equal(a,b):
    if a==b:
        return True
    try:
        return math.isclose(float(a),float(b),rel_tol=1e-10,abs_tol=1e-7)
    except ValueError:
        return False


def main():
    subprocess.run([sys.executable,'audit/check.py'],check=True)
    dest = Path('runs/comparison')
    check(not dest.is_symlink(), 'Unexpected symlink')
    with tempfile.TemporaryDirectory(dir='runs') as temp:
        folder = Path(temp)
        subprocess.run(['Rscript','--vanilla',str(Path(__file__).with_name('study.R')),temp],check=True)
        files = {p.name for p in folder.iterdir()}
        check(files=={n+'.csv' for n in 'membership summary scores by_year calendar adjacent reconciliation sensitivity'.split()},'File set')
        with (folder/'summary.csv').open() as f:
            results = list(csv.DictReader(f))
        ref = {'CL':138.26298307,'BF':179.12430688,'Cape':135.51339975,'ReportedCL':102.81601388}
        for name,expected in ref.items():
            row, = [r for r in results if (r['Year'],r['Cohort'],r['Method'])==('1997','All',name)]
            check(equal(row['Absolute'],str(expected)),name+' reference mismatch')
        subprocess.run([sys.executable,str(Path(__file__).with_name('verify.py')),temp],check=True)
        if dest.exists():
            for name in sorted(files):
                old,new = rows(dest/name),rows(folder/name)
                check(len(old)==len(new), name+' row count')
                for i,(a,b) in enumerate(zip(old,new)):
                    check(len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b)),f'{name} row {i+1} differs')
            print('Eight comparison tables agree within tolerance.')
        else:
            folder.rename(dest)
            print('Created runs/comparison')
    subprocess.run([sys.executable,'run.py','verify'],check=True)


if __name__=='__main__':
    main()
