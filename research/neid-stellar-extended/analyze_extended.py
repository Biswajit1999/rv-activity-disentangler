"""Season-matched HD 185144 / HD 95735 chromatic restart check, not absolute RV."""
import argparse,csv,hashlib,json
from collections import defaultdict
from datetime import date
from pathlib import Path
import numpy as np
from astropy.io import fits

BLUE=set(range(123,158))
RED=set(range(98,113))
MASK={'HD 185144':'G8_espresso.txt','HD 95735':'M2_espresso.txt'}
def extract(path,row):
    if not path.exists():return dict(row,reason='missing_file')
    with fits.open(path,memmap=True) as h:
        m=h[0].header;c=h['CCFS'].header
        w=h['SCIWAVE'].data; f=h['SCIFLUX'].data; v=h['SCIVAR'].data
        if not w.shape==f.shape==v.shape==(122,9216):
            raise ValueError('Unexpected array layout')
        if h['SCIWAVE'].header['CUNIT1'].lower() not in ('angstrom','angstroms','ang'):
            raise ValueError('Expected wavelength in angstroms')
        want={'OBJECT':row['target'],'E_VER':'v1.5.3','OBS-MODE':'HR','OBSTYPE':'Sci',
              'WAVECAL':'LFCplusThAr','DRIFTFUN':'dailymodel0'}
        fail=[k for k,z in want.items() if m.get(k)!=z]
        if c.get('CCFMASK')!=MASK[row['target']]: fail.append('CCFMASK')
        berv=m.get('SSBRV100')
        if berv is None or not np.isfinite(berv):fail.append('SSBRV100')
        orders={}
        for k in sorted(BLUE|RED):
            i=173-k
            nm=float(np.median(w[i,3000:6000]))/10
            if not (59000<k*nm<64000): raise ValueError(f'Unexpected wavelength mapping {k}')
            rv=c.get(f'CCFRV{k:03d}');wt=c.get(f'CCFWT{k:03d}')
            if rv is None or rv==0 or wt is None or wt<=0 or not np.isfinite([rv,wt]).all():continue
            fx=f[i,3000:6000]; var=v[i,3000:6000]
            good=np.isfinite(fx)&np.isfinite(var)&(var>0)
            if np.count_nonzero(good)<=1500:continue
            snr=float(np.median(fx[good]/np.sqrt(var[good])))
            if np.isfinite(snr):orders[k]=(1000*rv,snr)
        out=dict(row,berv=berv,extsnr=m.get('EXTSNR'),weight_policy='positive CCFWT, equal across orders',
                 orders=orders,reason=','.join(fail) or None)
    with path.open('rb') as b: out['sha256']=hashlib.file_digest(b,'sha256').hexdigest()
    return out

def usable(r,snr):
    return {k for k,v in r['orders'].items() if v[1]>=snr}
def contrast(r,blue,red):
    return float(np.mean([r['orders'][k][0] for k in blue])-np.mean([r['orders'][k][0] for k in red]))
def summarize(values):
    if not values: return None
    months=defaultdict(list)
    for pair,value in values.items():months[pair[:2]].append(value)
    out=dict(mean=float(np.mean(list(values.values()))),median=float(np.median(list(values.values()))),
             n=len(values),month_means={k:float(np.mean(v)) for k,v in months.items()})
    if len(months)>1:
        loo=[np.mean([v for k,v in values.items() if k[:2]!=m]) for m in months]
        out['leave_month_out_range']=[float(min(loo)),float(max(loo))]
    if len(months)>=4:
        groups=list(months.values())
        draw=np.random.default_rng(20261208).integers(0,len(groups),(15000,len(groups)))
        sums=np.array([sum(g) for g in groups])
        ns=np.array([len(g) for g in groups])
        vals=sums[draw].sum(axis=1)/ns[draw].sum(axis=1)
        out['month_bootstrap_95_diagnostic_m_s']=np.quantile(vals,[.025,.975]).tolist()
    return out
def placebo(records,snr,blue,red):
    results={}
    for era in ('Run 1','Run 2'):
        dates=sorted([r for r in records if r['era']==era and not r['reason']
                      and set(blue+red)<=usable(r,snr)],key=lambda r:r['utc_date'])
        shifts={};i=0
        while i+1<len(dates):
            a,b=dates[i:i+2]
            gap=(date.fromisoformat(b['utc_date'])-date.fromisoformat(a['utc_date'])).days
            if gap<=20 and abs(a['berv']-b['berv'])<=5:
                shifts[f'{a["utc_date"]}/{b["utc_date"]}']=contrast(a,blue,red)-contrast(b,blue,red)
                i+=2
            else:i+=1
        results[era]={'shifts_m_s':shifts,'n':len(shifts),
                      'mean_m_s':float(np.mean(list(shifts.values()))) if shifts else None}
    return results
def analyze(records,snr, max_berv,pilot,order_override=None):
    raw=defaultdict(dict)
    for r in records:
        if r['era'] in raw[r['pair']]:raise ValueError('duplicate pair era')
        raw[r['pair']][r['era']]=r
    accepted={}; rejected={}
    for p, pair in sorted(raw.items()):
        a,b=(pair[k] for k in ('Run 1','Run 2'))
        if a['reason'] or b['reason']:
            rejected[p]=[a['reason'],b['reason']];continue
        if abs(a['berv']-b['berv'])>max_berv:
            rejected[p]='BERV';continue
        accepted[p]=(a,b)
    common=set.intersection(*(usable(r,snr) for ab in accepted.values() for r in ab)) if accepted else set()
    if order_override is not None: common &= order_override
    blue=sorted(common&BLUE);red=sorted(common&RED)
    out=dict(snr=snr,max_berv=max_berv,n_pairs=len(accepted),blue=blue,red=red,rejected=rejected)
    if min(len(blue),len(red))<5 or len(accepted)<5:return dict(out,status='insufficient_support')
    vals={p:contrast(a,blue,red)-contrast(b,blue,red) for p,(a,b) in accepted.items()}
    fresh={p:v for p,v in vals.items() if not any(r['l2filename'] in pilot for r in accepted[p])}
    return dict(out,status='exploratory',values=vals,all=summarize(vals),held_out=summarize(fresh),
                placebo=placebo(records,snr,blue,red))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('fitsdir',type=Path)
    p.add_argument('pilot',type=Path);p.add_argument('result',type=Path)
    p.add_argument('--target',choices=MASK)
    p.add_argument('--extract-cache',type=Path)
    a=p.parse_args()
    with a.pilot.open(newline='') as f:pilot={r['l2filename'] for r in csv.DictReader(f)}
    with a.manifest.open(newline='') as f:rows=[r for r in csv.DictReader(f) if not a.target or r['target']==a.target]
    if not rows or len({r['l2filename'] for r in rows})!=len(rows):raise ValueError('Unexpected manifest')
    records=defaultdict(list)
    for r in rows:
        name=r['l2filename']
        if Path(name).name!=name:raise ValueError('Unexpected FITS name')
        d=extract(a.fitsdir/name,r);records[r['target']].append(d)
    result={'targets':{k:{f'snr{s}_berv{b}':analyze(v,s,b,pilot) for s in (20,30,50) for b in (5,10)}
                       for k,v in records.items()},
            'files':[{k:v for k,v in r.items() if k!='orders'} for rs in records.values() for r in rs]}
    if len(records)==2:
        base=[r['snr30_berv5'] for r in result['targets'].values()]
        common=set(base[0]['blue']+base[0]['red'])&set(base[1]['blue']+base[1]['red'])
        result['same_orders_both_stars']={k:analyze(v,30,5,pilot,common) for k,v in records.items()}
        contrasts={}
        for k,v in result['same_orders_both_stars'].items():
            primary=result['targets'][k]['snr30_berv5']
            if (
                v['status']=='exploratory' and primary['status']=='exploratory'
                and v['red']==primary['red'] and v['values'].keys()==primary['values'].keys()
                and len(v['blue'])<len(primary['blue'])
            ):
                n=len(primary['blue']); m=len(v['blue'])
                contrasts[k]={
                    'shared_blue_orders':m,
                    'excluded_blue_orders':sorted(set(primary['blue'])-set(v['blue'])),
                    'excluded_blue_only_mean_m_s':(n*primary['all']['mean']-m*v['all']['mean'])/(n-m)
                }
        result['blue_support_decomposition']=contrasts
    a.result.write_text(json.dumps(result,separators=(',',':'),allow_nan=False)+'\n')
    if a.extract_cache:a.extract_cache.write_text(json.dumps(dict(records),separators=(',',':'),allow_nan=False)+'\n')
    for t,x in result['targets'].items():
        for n,u in x.items():print(t,n,u['n_pairs'],len(u['blue']),len(u['red']),u.get('all'),u.get('held_out'))
if __name__=='__main__':main()
