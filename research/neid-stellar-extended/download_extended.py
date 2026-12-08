import argparse,csv
from pathlib import Path
from astropy.table import Table
from nexsci_rv import NEIDArchive
p=argparse.ArgumentParser()
p.add_argument('manifest')
p.add_argument('destination',type=Path)
p.add_argument('--target',choices=['HD 185144','HD 95735'])
p.add_argument('--reuse',type=Path)
p.add_argument('--accept-large-download',action='store_true')
a=p.parse_args()
if not a.accept_large_download: p.error('Use --accept-large-download on a suitable connection')
with open(a.manifest,newline='') as f:
    rows=[x for x in csv.DictReader(f) if not a.target or x['target']==a.target]
if not rows or len(rows)>84 or len({x['l2filename'] for x in rows})!=len(rows):
    raise ValueError('Unexpected manifest size or duplicate entries')
a.destination.mkdir(exist_ok=True,parents=True)
todo=[]
for x in rows:
    name=x['l2filename']
    if Path(name).name!=name: raise ValueError('Invalid filename')
    t=a.destination/name
    if a.reuse and (a.reuse/name).is_file() and not t.exists():
        t.hardlink_to(a.reuse/name)
    if not t.exists(): todo.append((name,x['l2filepath']))
if todo:
    t=Table(rows=todo,names=('l2filename','l2filepath'))
    NEIDArchive().download(t,outdir=a.destination,data_level='l2',workers=8)
print(f'{len(rows)} selected; {len(todo)} fetched')
