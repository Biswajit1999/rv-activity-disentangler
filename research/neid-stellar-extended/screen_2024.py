"""Metadata feasibility screen for the held-out 2024 laser-comb upgrade."""
import csv,io,json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from urllib.request import urlopen
BASE='https://neid.ipac.caltech.edu/TAP/sync'
TARGETS=['HD 185144','HD 10700','HD 95735']
def query(target):
    q=f"SELECT object,obsdate,l2filename,l2filepath,swversion FROM neidl2 WHERE object='{target}'"
    url=BASE+'?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',MAXREC=5000,QUERY=q))
    with urlopen(url,timeout=45) as r: rows=list(csv.DictReader(io.StringIO(r.read().decode('utf-8-sig'))))
    if not rows or len(rows)>=5000:raise ValueError(f'Unusable query result for {target}')
    c=defaultdict(lambda:defaultdict(set))
    for row in rows:
        day=row['obsdate'][:10]
        if '2023-09-01'<=day<'2024-07-02':
            era='pre_upgrade_etalon_present'
        elif '2024-08-24'<=day<'2025-12-09':
            era='post_upgrade'
        else:continue
        c[row['swversion']][era].add(day)
    return {i:{e:sorted(d) for e,d in x.items()} for i,x in c.items()}
if __name__=='__main__':
    with ThreadPoolExecutor(max_workers=3) as p:
        out=dict(zip(TARGETS,p.map(query,TARGETS)))
    print(json.dumps(out,indent=2))
