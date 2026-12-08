"""NEID 2024 upgrade contrast on one standard star, with stable-band checks."""
import argparse,csv,hashlib,json
from collections import defaultdict
from datetime import date
from itertools import product
from pathlib import Path
import numpy as np
from astropy.io import fits

# Guard regions around the approximate pre/post coverage boundaries.
BANDS={'blue_control':(425.,446.),'switch_candidate':(468.,492.),'red_control':(550.,620.)}

def band(nm):
    return next((k for k,(a,b) in BANDS.items() if a<=nm<b),None)

def extract(path,row,expected_target='HD 185144',expected_mask='G8_espresso.txt'):
    with fits.open(path,memmap=True) as h:
        p=h[0].header;c=h['CCFS'].header; wave=h['SCIWAVE'];w=wave.data
        f=h['SCIFLUX'].data; var=h['SCIVAR'].data
        if w.shape!=f.shape or w.shape!=var.shape or w.shape!=(122,9216):
            raise ValueError('Unexpected wavelength arrays')
        if wave.header['CUNIT1'].lower() not in ('angstrom','angstroms','ang'):
            raise ValueError('Expected wavelengths in angstroms')
        expected={'OBJECT':expected_target,'E_VER':'v1.5.2','OBSTYPE':'Sci','OBS-MODE':'HR','DRIFTFUN':'dailymodel0'}
        fails=[k for k,v in expected.items() if p.get(k)!=v]
        if c.get('CCFMASK')!=expected_mask:fails.append('CCFMASK')
        berv=p.get('SSBRV100')
        if berv is None or not np.isfinite(berv): fails.append('SSBRV100')
        wavecal=p.get('WAVECAL')
        if wave.header.get('WAVECAL') and wave.header.get('WAVECAL')!=wavecal:fails.append('SCI/PRIMARY WAVECAL disagree')
        dq=p.get('DQLEVEL1')
        if dq is not None:
            try: etalon_flag=bool(int(dq,0) & (1<<54)) if isinstance(dq,str) else bool(int(dq)&(1<<54))
            except ValueError: etalon_flag=None
        else: etalon_flag=None
        # Use DQ bit 54 as an audit field only: published format and operations
        # documentation differ on its interpretation. Date windows and nominal
        # science-fiber headers define primary QC.
        orders={}
        for k in range(78,163):
            ix=173-k
            nm=float(np.median(w[ix,3000:6000]))/10.
            if not 59000<k*nm<64000:raise ValueError(f'Unexpected physical-order mapping ({k})')
            category=band(nm)
            if category is None:continue
            rv=c.get(f'CCFRV{k:03d}'); wt=c.get(f'CCFWT{k:03d}')
            if rv is None or rv==0 or wt is None or wt<=0 or not np.isfinite([rv,wt]).all():continue
            v=var[ix,3000:6000];fx=f[ix,3000:6000]
            q=np.isfinite(v)&np.isfinite(fx)&(v>0)
            if np.count_nonzero(q)<=1500:continue
            snr=float(np.median(fx[q]/np.sqrt(v[q])))
            if np.isfinite(snr):orders[k]={'band':category,'nm':nm,'rv_m_s':1000*rv,'snr':snr}
        history=[str(x) for x in p.get('HISTORY',[])]
        master_keys=('HR LFC Modes Master','HR Etalon Peak Master','HR ThAr Master')
        masters={k:next((x.partition(': ')[2] for x in history if x.startswith(k+': ')),None) for k in master_keys}
        rec=dict(row,berv=berv,orders=orders,fail=fails,wavecal=wavecal,driftfun=p.get('DRIFTFUN'),
                 masters=masters,mask=c.get('CCFMASK'),
                 dqlevel1=None if dq is None else str(dq),dqlevel1_bit54=etalon_flag,
                 science_zptdrift=wave.header.get('ZPTDRIFT'))
    with path.open('rb') as data:rec['sha256']=hashlib.file_digest(data,'sha256').hexdigest()
    return rec

def contrasts(delta):
    a,b,c=(delta[k] for k in BANDS)
    return {'switch_minus_blue':b-a,'switch_minus_red':b-c,
            'blue_minus_red_control':a-c,'switch_minus_mean_controls':b-(a+c)/2}

def episode(a,b,support):
    return contrasts({label:float(np.mean([a['orders'][k]['rv_m_s']-b['orders'][k]['rv_m_s'] for k in order]))
                      for label,order in support.items()})

def summaries(report):
    if not report:return None
    cols=list(next(iter(report.values())).keys())
    return {k:float(np.mean([r[k] for r in report.values()])) for k in cols}

def analyze(records,snr,max_berv,allow_modified=False):
    grouped=defaultdict(dict)
    for rec in records:
        if rec['era'] in grouped[rec['pair']]:raise ValueError('Duplicate era')
        grouped[rec['pair']][rec['era']]=rec
    accepted={};exclusions={}
    admissible={'LFCplusThAr'}|({'LFCplusThArModified'} if allow_modified else set())
    for name,pair in grouped.items():
        a,b=(pair[x] for x in ('pre','post'))
        failures=[f'{r["era"]}:{k}' for r in (a,b) for k in r['fail']]
        failures.extend(f'{r["era"]}:WAVECAL={r["wavecal"]}' for r in (a,b) if r['wavecal'] not in admissible)
        if failures: exclusions[name]=failures;continue
        if abs(a['berv']-b['berv'])>max_berv:
            exclusions[name]=['BERV'];continue
        accepted[name]=(a,b)
    label_support={k:[] for k in BANDS}
    if accepted:
        o=[{(k,o['band']) for k,o in r['orders'].items() if o['snr']>=snr}
           for pair in accepted.values() for r in pair]
        for k,b in sorted(set.intersection(*o)):label_support[b].append(k)
    base=dict(snr=snr,max_berv_km_s=max_berv,allow_modified=allow_modified,
              accepted=list(accepted),excluded=exclusions,orders=label_support)
    if len(accepted)<5 or min(map(len,label_support.values()))<4:
        return dict(base,status='insufficient_support')
    values={p:episode(*x,label_support) for p,x in accepted.items()}
    months=sorted(set(p[:2] for p in values))
    rng=np.random.default_rng(20261208)
    ref=np.array([s['switch_minus_mean_controls'] for s in values.values()])
    sims=rng.choice(ref,(16000,len(ref)),replace=True).mean(axis=1)
    within={}
    for era in ('pre','post'):
        rows=sorted((r for q in accepted.values() for r in q if r['era']==era),key=lambda r:r['utc_date'])
        pairs={};i=0
        while i+1<len(rows):
            a,b=rows[i:i+2]
            dt=(date.fromisoformat(b['utc_date'])-date.fromisoformat(a['utc_date'])).days
            if dt<=20 and abs(a['berv']-b['berv'])<=max_berv:
                pairs[f'{a["utc_date"]}/{b["utc_date"]}']=episode(a,b,label_support)
                i+=2
            else:i+=1
        within[era]=dict(n=len(pairs),means_m_s=summaries(pairs),pairs=pairs)
    return dict(base,status='exploratory',pair_results_m_s=values,means_m_s=summaries(values),
                switch_vs_controls_iid_pair_95_diagnostic_m_s=np.quantile(sims,[.025,.975]).tolist(),
                leave_one_month_out={m:summaries({k:v for k,v in values.items() if k[:2]!=m}) for m in months},
                same_era_placebos=within)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path)
    p.add_argument('fitsdir',type=Path);p.add_argument('result',type=Path)
    p.add_argument('--orders-csv',type=Path);a=p.parse_args()
    with a.manifest.open(newline='') as f:rows=list(csv.DictReader(f))
    records=[]
    for r in rows:
        x=r['l2filename']
        if Path(x).name!=x:raise ValueError('Unexpected FITS path')
        records.append(extract(a.fitsdir/x,r))
    tests={f'snr{s}_berv{b}_modified{int(m)}':analyze(records,s,b,m)
           for s,b,m in product((30,50),(5,10),(False,True))}
    a.result.write_text(json.dumps(dict(bands_nm=BANDS,
        files=[{k:v for k,v in r.items() if k!='orders'} for r in records],tests=tests),
        separators=(',',':'),allow_nan=False)+'\n')
    if a.orders_csv:
        with a.orders_csv.open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=['file','pair','era','order','band','nm','rv_m_s','snr'],lineterminator='\n')
            writer.writeheader()
            for r in records:
                for order,values in sorted(r['orders'].items()):
                    writer.writerow(dict(file=r['l2filename'],pair=r['pair'],era=r['era'],order=order,**values))
    for k,v in tests.items():print(k,len(v['accepted']),{x:len(y) for x,y in v['orders'].items()},v.get('means_m_s'))
