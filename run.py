"""Run from any directory with Python 3.9+ and R 4.2+."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
SOURCE = Path('data/raw/ppauto.rda')
PIN = '1a5ce233d0f587ae35bb596e31dfdb5f183b8705885f7b07dd06f74aa38eee45'
URLS = [
    'https://raw.githubusercontent.com/casact/raw_package/e7a5f924ec4ec44145f4db989ac10d792ac5a02a/data/ppauto.rda',
    'https://raw.githubusercontent.com/cran/raw/master/data/ppauto.rda'
]
FIT = ['members','triangles','forecast','pattern','diagnostics']
CODE = ['PROTOCOL.md','R/input.R','R/forecast.R','R/score.R','scripts/fit.R',
        'scripts/score.R','tests/test.R','run.py']

def ensure(ok, msg):
    if not ok:
        raise SystemExit(msg)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def obtain():
    if not SOURCE.exists():
        SOURCE.parent.mkdir(parents=True,exist_ok=True)
        for url in URLS:
            try:
                with urlopen(url, timeout=30) as response:
                    data = response.read(59213)
            except OSError as err:
                print('Download failed', url, err)
                continue
            if digest(data) == PIN:
                with SOURCE.open('xb') as out:
                    out.write(data)
                print('Source', url)
                break
    ensure(SOURCE.is_file(), 'Download the pinned file in DATA.md to '+str(SOURCE)+' and rerun.')
    ensure(digest(SOURCE.read_bytes()) == PIN, 'Source hash mismatch. Existing file preserved.')
    print('Verified ppauto.rda',PIN,flush=True)

def r(script,*args):
    ensure(shutil.which('Rscript'), 'Rscript required. Ensure R is on PATH.')
    subprocess.run(['Rscript','--vanilla',script,*args],check=True)

def manifest(dest):
    paths = [Path(p) for p in CODE]+[SOURCE]+[dest/(name+'.csv') for name in FIT]
    return {str(p):digest(p.read_bytes()) for p in paths}

def verify(dest):
    path = dest/'freeze.json'
    ensure(path.is_file(), 'Missing forecast freeze. Run fit first.')
    ensure(json.loads(path.read_text()) == manifest(dest),'Changed data, protocol, code or forecasts. Use a new run name.')

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['test','fetch','fit','score','verify','all'])
    parser.add_argument('--name', default='baseline')
    args = parser.parse_args()
    ensure(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,60}',args.name),'Invalid run name')
    dest = Path('runs')/args.name
    if args.action in ('test','fit','all'):
        r('tests/test.R')
    if args.action == 'test':
        return
    obtain()
    if args.action == 'fetch':
        return
    if args.action in ('fit','all'):
        ensure(not dest.exists(),'Run exists. Choose a fresh --name, or use score or verify.')
        dest.mkdir(parents=True)
        r('scripts/fit.R',str(dest))
        (dest/'freeze.json').write_text(json.dumps(manifest(dest),indent=2,sort_keys=True)+'\n')
    verify(dest)
    print('Forecast freeze verified',digest((dest/'freeze.json').read_bytes()),flush=True)
    if args.action in ('score','all'):
        ensure(not any((dest/f).exists() for f in ['summary.csv','by_year.csv','scores.json']),
               'Scored files exist. Use verify or choose a new run.')
        r('scripts/score.R',str(dest))
        verify(dest)
        hashes = {f:digest((dest/f).read_bytes()) for f in ['summary.csv','by_year.csv','freeze.json']}
        (dest/'scores.json').write_text(json.dumps(hashes,indent=2,sort_keys=True)+'\n')
    if (dest/'scores.json').exists():
        actual = {f:digest((dest/f).read_bytes()) for f in ['summary.csv','by_year.csv','freeze.json']}
        ensure(actual==json.loads((dest/'scores.json').read_text()),'Score checksum mismatch.')
        print('Score checksums verified.')
    elif args.action=='verify':
        ensure(not any((dest/f).exists() for f in ['summary.csv','by_year.csv']),'Incomplete score run.')
        print('Forecasts only. Outcomes not yet scored.')
    print('Output',dest.resolve())

if __name__=='__main__':
    main()
