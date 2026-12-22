"""Rebuild in isolation using only Python's standard library and base R."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SOURCE = Path('data/raw/ppauto.rda')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def compare(ref, actual):
    with ref.open(encoding='utf8',newline='') as f, actual.open(encoding='utf8',newline='') as g:
        a,b = list(csv.reader(f)),list(csv.reader(g))
    require(len(a)==len(b) and a[0]==b[0], f'{ref.name} header or length')
    for i,(row,other) in enumerate(zip(a[1:],b[1:]),2):
        require(len(row)==len(other)==len(a[0]), f'{ref.name} row {i} width')
        for key,x,y in zip(a[0],row,other):
            if x==y:
                continue
            try:
                ok = math.isclose(float(x),float(y),abs_tol=1e-7,rel_tol=1e-10)
            except ValueError:
                ok = False
            require(ok, f'{ref.name} row {i} {key} differs: {x} vs {y}')


def checks(root):
    ref = root/'reference'
    checksums = json.loads((ref/'scores.json').read_text())
    for name,digest in checksums.items():
        require(hashlib.sha256((ref/name).read_bytes()).hexdigest()==digest, 'Changed reference '+name)
    for name,digest in json.loads((ref/'freeze.json').read_text()).items():
        path = Path(name)
        if path.parts[0]=='runs':
            if path.name in ('members.csv','triangles.csv'):
                continue
            path = ref/path.name
        else:
            path = root/path
        require(hashlib.sha256(path.read_bytes()).hexdigest()==digest, 'Frozen input differs '+name)
    for name in ('by_year','summary','forecast','diagnostics','pattern'):
        compare(ref/(name+'.csv'),root/'runs/baseline'/(name+'.csv'))
    print('Five baseline tables agree within tolerance.',flush=True)
    for file in (root/'README.md',root/'publications/README.md'):
        for link in re.findall(r'\]\(([^)]+)\)',file.read_text()):
            if not link.startswith(('http://','https://')):
                require((file.parent/link.split('#')[0]).is_file(),'Missing link '+link)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--committed',action='store_true',help='Check a detached clone of the current commit')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='motor-review-') as tmp:
        root = Path(tmp)/'study'
        if args.committed:
            rev = subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
            subprocess.run(['git','clone','--quiet','--no-local','--no-checkout',str(ROOT),str(root)],check=True)
            subprocess.run(['git','checkout','--quiet','--detach',rev],cwd=root,check=True)
            print('Checking commit',rev,flush=True)
            require(not (root/'runs').exists() and not (root/'data/raw').exists(),'Generated or raw files tracked')
        else:
            root.mkdir()
            for name in ('.github','R','audit','comparison','monitor','panel','publications','reference','scripts','supplement','tests'):
                shutil.copytree(ROOT/name,root/name,ignore=shutil.ignore_patterns('__pycache__','.DS_Store'))
            for name in ('LICENSE','README.md','PROTOCOL.md','DATA.md','run.py','review.py','report.py'):
                shutil.copyfile(ROOT/name,root/name)
        if (ROOT/SOURCE).is_file():
            (root/SOURCE).parent.mkdir(exist_ok=True,parents=True)
            shutil.copyfile(ROOT/SOURCE,root/SOURCE)
        for cmd in ('tests/test_rebuild.py','run.py all','review.py','supplement/run.py',
                    'panel/run.py','monitor/run.py','audit/check.py','comparison/run.py',
                    'publications/build.py','run.py verify'):
            print('Running',cmd,flush=True)
            subprocess.run([sys.executable,'-B',*cmd.split()],cwd=root,check=True)
        checks(root)
        if args.committed:
            subprocess.run(['git','diff','--exit-code','HEAD','--'],cwd=root,check=True)
        print('Full rebuild passed. Original runs preserved.')


if __name__=='__main__':
    main()
