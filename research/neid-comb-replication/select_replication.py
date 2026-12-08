"""Metadata-only replication target selection, keeping the first experiment's date rule."""
import csv,io,json,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
sibling=Path(__file__).resolve().parents[1]/'neid-comb-upgrade-2024'
if sibling.exists():sys.path.insert(0,str(sibling))
from select_upgrade import BASE,choose

SPRING=['HD 166620','HD 186408','HD 221354','HD 190360','HD 201091']
AUTUMN=['HD 10700','HD 10780','HD 4628','HD 10476','HD 9407']
PROTOCOL={'spring':(SPRING,'2024','2025','03-15','05-31',('03','04','05')),
          'autumn':(AUTUMN,'2023','2025','09-15','11-30',('09','10','11'))}
def query(target,pre,post,start,stop):
    q=f"SELECT object,obsdate,l2filename,l2filepath,swversion FROM neidl2 WHERE object='{target}'"
    url=BASE+'?'+urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',MAXREC=5000,QUERY=q))
    with urlopen(url,timeout=50) as f:
        rs=list(csv.DictReader(io.StringIO(f.read().decode('utf-8-sig'))))
    if not rs or len(rs)>=5000:raise ValueError(f'Missing/truncated data for {target}')
    rows=[]
    for r in sorted(rs,key=lambda x:x['obsdate']):
        date=r['obsdate'][:10]
        if r['swversion']=='v1.5.2' and date[:4] in (pre,post) and start<=date[5:]<=stop:
            rows.append(dict(era='pre' if date.startswith(pre) else 'post',utc_date=date,**r))
    return rows
def screen(sources,targets,months):
    report={}
    for target in targets:
        rows=sources[target]; paired=list(choose(rows,months))
        report[target]=dict(dates={era:len({r['utc_date'] for r in rows if r['era']==era})
                                   for era in ('pre','post')},
                            pairs=len(paired)//2,months=sorted({r['pair'][:2] for r in paired}))
    eligible=[t for t in targets if report[t]['pairs']>=8 and len(report[t]['months'])>=2]
    return dict(candidates=report,priority=targets,selected=eligible[0] if eligible else None)
def write_csv(path,rows):
    with Path(path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--refresh',action='store_true');p.add_argument('--window',choices=PROTOCOL,default='spring');a=p.parse_args()
    targets,pre,post,start,stop,months=PROTOCOL[a.window]
    inputs=f'{a.window}_screen_inputs.csv'
    if a.refresh:
        with ThreadPoolExecutor(max_workers=4) as pool:sources=dict(zip(targets,pool.map(lambda x:query(x,pre,post,start,stop),targets)))
        write_csv(inputs,[r for t in targets for r in sources[t]])
    else:
        with open(inputs,newline='') as f:rows=list(csv.DictReader(f))
        sources={t:[r for r in rows if r['object']==t] for t in targets}
    out=screen(sources,targets,months)
    Path(f'{a.window}_screen.json').write_text(json.dumps(out,indent=2)+'\n')
    print(json.dumps(out,indent=2))
    if out['selected']:write_csv(f'{a.window}_manifest.csv',list(choose(sources[out['selected']],months)))

    # Secondary check declared after screening, before reading any RVs.
    # It does not replace the failed eight-pair replication criterion.
    if a.window=='autumn' and out['selected'] is None:
        tau=out['candidates']['HD 10700']
        if tau['pairs']>=5 and len(tau['months'])>=2:
            write_csv('autumn_exploratory_manifest.csv',list(choose(sources['HD 10700'],months)))
