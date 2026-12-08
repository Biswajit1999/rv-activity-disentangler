"""Fixed calendar matching: maximize pair count then minimize day-of-month distance."""
import csv, functools, sys
TARGETS=('HD 185144','HD 95735')
def matches(a,b):
    if len(a)>len(b):
        return [(y,x) for x,y in matches(b,a)]
    @functools.lru_cache(None)
    def solve(i,j):
        if i==len(a):return (0,())
        if len(a)-i>len(b)-j:return (10**9,())
        distance=abs(int(a[i]['utc_date'][-2:])-int(b[j]['utc_date'][-2:]))
        cost,pairs=solve(i+1,j+1)
        take=(cost+distance,((i,j),)+pairs)
        skip=solve(i,j+1)
        return min(take,skip)
    return [(a[i],b[j]) for i,j in solve(0,0)[1]]
def select(records):
    out=[]
    for target in TARGETS:
        for month in range(1,13):
            eras=[]
            for era in ('Run 1','Run 2'):
                dated={}
                for r in sorted(records,key=lambda r:r['obsdate']):
                    if r['target']==target and r['era']==era and r['swversion']=='v1.5.3' and int(r['utc_date'][5:7])==month:
                        dated.setdefault(r['utc_date'],r)
                eras.append(sorted(dated.values(),key=lambda r:(r['utc_date'][-2:],r['utc_date'])))
            for i,(one,two) in enumerate(matches(*eras),1):
                for r in (one,two):
                    out.append(dict(pair=f'{month:02}-{i:02}',**r))
    return out
if __name__=='__main__':
    with open(sys.argv[1],newline='') as f:r=select(list(csv.DictReader(f)))
    w=csv.DictWriter(sys.stdout,fieldnames=list(r[0]),lineterminator='\n')
    w.writeheader();w.writerows(r)
