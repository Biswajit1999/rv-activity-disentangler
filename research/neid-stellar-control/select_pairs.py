"""Match v1.5.3 control-star observing dates within the same calendar month."""
import csv, itertools, sys
from pathlib import Path
def select(manifest):
    with open(manifest,newline='') as f:
        rows=[r for r in csv.DictReader(f) if r['target']=='HD 185144' and r['swversion']=='v1.5.3']
    for P in ['04','05']:
        a=[]
        for era in ('Run 1','Run 2'):
            by_date={}
            for row in sorted(rows,key=lambda r:(r['obsdate'],r['l2filename'])):
                if row['era']==era and row['utc_date'][5:7]==P:
                    by_date.setdefault(row['utc_date'],row)
            a.append(list(by_date.values()))
        # For fixed ordered dates the optimal absolute-distance matching is monotone.
        short,long=(0,1) if len(a[0])<=len(a[1]) else (1,0)
        day=lambda x:int(x['utc_date'][8:10])
        fixed=a[short]
        options=itertools.combinations(a[long],len(fixed))
        chosen=min(options,key=lambda opts:sum(abs(day(x)-day(y)) for x,y in zip(fixed,opts)))
        for i,(x,y) in enumerate(zip(fixed,chosen),1):
            for row in (x,y):
                yield dict(pair=f'{P}-{i:02}',**row)
if __name__=='__main__':
    rows=list(select(sys.argv[1]))
    writer=csv.DictWriter(sys.stdout,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
