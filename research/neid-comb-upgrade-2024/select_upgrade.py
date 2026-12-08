"""Version-matched HD 185144 date pairs before and after the 2024 NEID upgrade."""
import argparse,csv,io,json,sys
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

# Avoid 2024 variations in lamp supply from June and the 2025 PCF replacement
# from June. Exclude the early-2025 etalon stabilization period.
BASE='https://neid.ipac.caltech.edu/TAP/sync'
ADQL="SELECT object,obsdate,l2filename,l2filepath,swversion FROM neidl2 WHERE object='HD 185144'"
def query(out):
    url=BASE+'?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',MAXREC=5000,QUERY=ADQL))
    with urlopen(url,timeout=40) as f:
        raw=list(csv.DictReader(io.StringIO(f.read().decode('utf-8-sig'))))
    if not raw or len(raw)>=5000 or 'l2filepath' not in raw[0]:raise ValueError('Missing or truncated archive result')
    keep=[]
    for r in sorted(raw,key=lambda x:x['obsdate']):
        day=r['obsdate'][:10];md=day[5:]
        if r['swversion']=='v1.5.2' and day[:4] in ('2024','2025') and '03-15'<=md<='05-31':
            keep.append(dict(era='pre' if day.startswith('2024') else 'post',utc_date=day,**r))
    if not keep: raise ValueError('No matching observations')
    with out.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(keep[0]),lineterminator='\n');w.writeheader();w.writerows(keep)
def choose(rows,months=("03","04","05")):
    for month in months:
        arrays=[]
        for era in ('pre','post'):
            distinct={}
            for r in sorted(rows,key=lambda r:(r['obsdate'],r['l2filename'])):
                if r['era']==era and r['utc_date'][5:7]==month:distinct.setdefault(r['utc_date'],r)
            arrays.append(list(distinct.values()))
        a,b=arrays
        good=sorted((abs(int(x['utc_date'][-2:])-int(y['utc_date'][-2:])),x['utc_date'],y['utc_date'],i,j)
                    for i,x in enumerate(a) for j,y in enumerate(b)
                    if abs(int(x['utc_date'][-2:])-int(y['utc_date'][-2:]))<=5)
        used_a=set();used_b=set()
        for _,__,___,i,j in good:
            if i in used_a or j in used_b:continue
            used_a.add(i);used_b.add(j)
            for x in (a[i],b[j]):
                yield dict(pair=f'{month}-{len(used_a):02}',**x)
            if len(used_a)>=4:break

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('candidate',type=Path)
    p.add_argument('--refresh',action='store_true');a=p.parse_args()
    if a.refresh:query(a.candidate)
    with a.candidate.open(newline='') as f:r=list(choose(list(csv.DictReader(f))))
    if not r or len(r)>24:raise ValueError('Unexpected pair count')
    w=csv.DictWriter(sys.stdout,fieldnames=list(r[0]),lineterminator='\n');w.writeheader();w.writerows(r)
