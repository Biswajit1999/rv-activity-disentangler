"""Paired one-exposure-per-date check of NEID HD 185144, physical order RVs."""
import argparse, csv, json, hashlib
from collections import defaultdict
from pathlib import Path
from itertools import product
import numpy as np
from astropy.io import fits

BLUE=range(123,158)
RED=range(98,113)
def inspect(path):
    with fits.open(path,memmap=True) as h:
        p=h[0].header
        c=h['CCFS'].header
        w=h['SCIWAVE'].data
        f=h['SCIFLUX'].data
        var=h['SCIVAR'].data
        if not w.shape==f.shape==var.shape==(122,9216):
            raise ValueError("Unexpected science array layout")
        if h['SCIWAVE'].header['CUNIT1'].lower() not in ('angstrom','angstroms','ang'):
            raise ValueError('Unexpected wavelength units')
        order_rv={}
        for order in [*BLUE,*RED]:
            i=173-order
            wl=float(np.median(w[i,3000:6000]))/10
            if not 59000<order*wl<64000:
                raise ValueError(f'{path.name}: order and wavelength disagree')
            rv=c.get(f'CCFRV{order:03d}')
            weight=c.get(f'CCFWT{order:03d}')
            fx=f[i,3000:6000]
            v=var[i,3000:6000]
            ok=np.isfinite(fx)&np.isfinite(v)&(v>0)
            snr=float(np.median(fx[ok]/np.sqrt(v[ok]))) if ok.sum()>1500 else None
            if rv is None or rv==0 or weight is None or weight<=0 or not np.isfinite([rv,weight]).all():
                continue
            order_rv[order]={'rv_m_s':1000*rv,'snr':snr,'nm':wl}
        expected={'OBJECT':'HD 185144','E_VER':'v1.5.3','OBS-MODE':'HR','OBSTYPE':'Sci',
                  'WAVECAL':'LFCplusThAr','DRIFTFUN':'dailymodel0'}
        reasons=[k for k,v in expected.items() if p.get(k)!=v]
        if c.get('CCFMASK')!='G8_espresso.txt':
            reasons.append('CCFMASK')
        berv=p.get('SSBRV100')
        if berv is None or not np.isfinite(berv):
            reasons.append('SSBRV100')
        return dict(mask=c.get('CCFMASK'),wavecal=p.get('WAVECAL'),driftfun=p.get('DRIFTFUN'),
                    berv_km_s=berv,extsnr=p.get('EXTSNR'),reasons=reasons,orders=order_rv)

def compare(records,min_snr,max_berv):
    pairs=defaultdict(dict)
    for r in records:
        if r['era'] in pairs[r['pair']]:
            raise ValueError('Duplicate era in manifest pair')
        pairs[r['pair']][r['era']]=r
    available={}
    rejected={}
    for p,eras in sorted(pairs.items()):
        if set(eras)!={'Run 1','Run 2'}:
            raise ValueError('Incomplete manifest pair')
        a,b=(eras[x] for x in ('Run 1','Run 2'))
        if a['reasons'] or b['reasons']:
            rejected[p]='metadata QC'
            continue
        if abs(a['berv_km_s']-b['berv_km_s'])>max_berv:
            rejected[p]='BERV difference'
            continue
        keys=set(a['orders'])&set(b['orders'])
        available[p]={k: a['orders'][k]['rv_m_s']-b['orders'][k]['rv_m_s'] for k in keys
                        if all(x['orders'][k]['snr'] is not None and x['orders'][k]['snr']>=min_snr for x in (a,b))}
    # No order-specific selection by observed shift. All retained pairs use the same orders.
    common=set.intersection(*(set(v) for v in available.values())) if available else set()
    blue=sorted(common&set(BLUE)); red=sorted(common&set(RED))
    out=dict(min_snr=min_snr,max_berv_km_s=max_berv,retained_pairs=list(available),rejected=rejected,
             blue_orders=blue,red_orders=red)
    if not (len(available)>=5 and len(blue)>=5 and len(red)>=5):
        return dict(out,status='insufficient_support')
    steps={p:float(np.mean([v[k] for k in blue])-np.mean([v[k] for k in red])) for p,v in available.items()}
    values=np.array(list(steps.values()))
    rng=np.random.default_rng(185144)
    samples=rng.choice(values,(12000,len(values)),replace=True).mean(axis=1)
    # Exchangeability is not guaranteed; these are diagnostics, not a detection p-value or CI.
    return dict(out,status='exploratory',pair_contrasts_m_s=steps,mean_m_s=float(values.mean()),
                median_m_s=float(np.median(values)),
                iid_pairs_95_diagnostic_m_s=np.quantile(samples,[.025,.975]).tolist(),
                leave_one_pair_range_m_s=[float((values.sum()-fn(values))/(len(values)-1)) for fn in (max,min)])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path); p.add_argument('fitsdir',type=Path); p.add_argument('result',type=Path)
    p.add_argument('--summary',type=Path)
    args=p.parse_args()
    with args.manifest.open(newline='') as f: manifest=list(csv.DictReader(f))
    records=[]
    for r in manifest:
        name=r['l2filename']
        if Path(name).name != name: raise ValueError('Malformed FITS filename')
        path=args.fitsdir/name
        one=inspect(path)
        with path.open('rb') as f: sha=hashlib.file_digest(f,'sha256').hexdigest()
        records.append(dict(r,sha256=sha,**one))
    tests=[compare(records,s,b) for s,b in product((30,50),(5,10,100))]
    args.result.write_text(json.dumps(dict(records=records,tests=tests),separators=(',',':'),allow_nan=False)+'\n')
    if args.summary:
        files=[{k:v for k,v in r.items() if k!='orders'} for r in records]
        args.summary.write_text(json.dumps(dict(records=files,tests=tests),indent=2,allow_nan=False)+'\n')
    print(json.dumps(tests,indent=2))
if __name__=='__main__':main()
