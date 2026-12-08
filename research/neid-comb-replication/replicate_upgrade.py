"""Same-order replication of the 2024 NEID chromatic signal on a second star."""
import argparse,csv,json,sys
from collections import Counter,defaultdict
from pathlib import Path
from astropy.io import fits
import numpy as np
# Support the isolated research workspace and the published sibling directory.
sibling=Path(__file__).resolve().parents[1]/'neid-comb-upgrade-2024'
if sibling.exists():sys.path.insert(0,str(sibling))
from audit_upgrade import extract,episode,summaries,BANDS

def pairs(rows):
    grouped=defaultdict(dict)
    for r in rows:
        if r['era'] in grouped[r['pair']]:raise ValueError('duplicate era')
        grouped[r['pair']][r['era']]=r
    if any(set(a)!={'pre','post'} for a in grouped.values()):raise ValueError('incomplete pair')
    return {p:(x['pre'],x['post']) for p,x in grouped.items()}

def choose_mask(rows,dir_):
    masks={}
    for r in rows:
        name=r['l2filename']
        if Path(name).name!=name:raise ValueError('bad filename')
        with fits.open(dir_/name,memmap=True) as f:
            masks[(r['pair'],r['era'])]=f['CCFS'].header.get('CCFMASK')
    count=Counter(a for (p,e),a in masks.items() if e=='pre' and a and masks[p,'post']==a)
    if not count:raise ValueError('No common mask')
    return min(count,key=lambda x:(-count[x],x))

def nominal(rows,allow_modified=False):
    ok={};bad={}
    wavecal={'LFCplusThAr','LFCplusThArModified'} if allow_modified else {'LFCplusThAr'}
    for p,x in pairs(rows).items():
        a,b=x
        reasons=[f'{r["era"]}:{msg}' for r in x for msg in r['fail']]
        reasons +=[f'{r["era"]}:{r["wavecal"]}' for r in x if r['wavecal'] not in wavecal]
        if not reasons and abs(a['berv']-b['berv'])>5:reasons.append('BERV')
        if reasons:bad[p]=reasons
        else:ok[p]=x
    return ok,bad
def available(r,snr):
    return {(k,v['band']) for k,v in r['orders'].items() if v['snr']>=snr}
def panel(ok,snr,orders):
    expected={(k,b) for b,ks in orders.items() for k in ks}
    good={p:x for p,x in ok.items() if all(expected<=available(r,snr) for r in x)}
    removed=sorted(ok.keys()-good.keys())
    record=dict(snr=snr,orders=orders,dates=list(good),rejected_order_support=removed)
    if len(good)<5 or len({x[:2] for x in good})<2 or min(map(len,orders.values()))<4:
        limited={p:episode(*x,orders) for p,x in good.items()} if good and min(map(len,orders.values()))>=4 else {}
        return dict(record,status='insufficient_support',pair_diagnostics_m_s=limited)
    values={p:episode(*x,orders) for p,x in good.items()}
    key='switch_minus_mean_controls'
    v=np.array([x[key] for x in values.values()])
    sim=np.random.default_rng(20261208).choice(v,(16000,len(v)),replace=True).mean(axis=1)
    moons=sorted({x[:2] for x in good})
    loo={m:summaries({k:x for k,x in values.items() if k[:2]!=m})[key] for m in moons}
    mean=summaries(values)
    # Separate wavelength structure from a shared achromatic term.
    per_order={}
    for k in orders['switch_candidate']:
        vv=[]
        for a,b in good.values():
            dc=float(np.mean([a['orders'][i]['rv_m_s']-b['orders'][i]['rv_m_s'] for i in orders['blue_control']]))+float(np.mean([a['orders'][i]['rv_m_s']-b['orders'][i]['rv_m_s'] for i in orders['red_control']]))
            vv.append(a['orders'][k]['rv_m_s']-b['orders'][k]['rv_m_s']-dc/2)
        per_order[k]=float(np.mean(vv))
    return dict(record,status='exploratory',pair_m_s=values,means_m_s=mean,negative_pairs=int(sum(v<0)),
                diagnostic_iid_95=np.quantile(sim,[.025,.975]).tolist(),leave_month_out=loo,
                switched_order_vs_controls_m_s=per_order)

def reference_records(audit,orders):
    files={}
    for x in audit['files']:
        k=x['l2filename']
        if k in files:raise ValueError('duplicate reference file')
        files[k]=dict(x,orders={})
    with orders.open(newline='') as f:
        for x in csv.DictReader(f):
            files[x['file']]['orders'][int(x['order'])]={'band':x['band'],'nm':float(x['nm']),
                                                        'rv_m_s':float(x['rv_m_s']),'snr':float(x['snr'])}
    return list(files.values())

def run(rows,dir_,ref,ref_orders):
    target=rows[0]['object']
    if any(r['object']!=target for r in rows):raise ValueError('Mixed target manifest')
    mask=choose_mask(rows,dir_)
    repl=[extract(dir_/r['l2filename'],r,target,mask) for r in rows]
    ra=json.loads(ref.read_text())
    frozen=ra['tests']['snr30_berv5_modified0']['orders']
    ok,failed=nominal(repl)
    prior,prior_bad=nominal(reference_records(ra,ref_orders))
    results={}
    for sr in (30,50):
        # Compute the intersection by S/N and calibration metadata only, with
        # no dependence on velocity and no removal of dates after seeing it.
        both=[available(r,sr) for d in (ok,prior) for xs in d.values() for r in xs]
        shared=set.intersection(*both) if both and ok and prior else set()
        common={b:[k for k in frozen[b] if (k,b) in shared] for b in BANDS}
        results[str(sr)]=dict(frozen_replication=panel(ok,sr,frozen),frozen_reference=panel(prior,sr,frozen),
                             shared_replication=panel(ok,sr,common),shared_reference=panel(prior,sr,common))
    relaxed,relaxed_bad=nominal(repl,allow_modified=True)
    relaxed_result=panel(relaxed,30,frozen)
    return dict(target=target,mask=mask,nominal_rejected=failed,reference_nominal_rejected=prior_bad,
                modified_header_sensitivity=relaxed_result,modified_header_rejected=relaxed_bad,
                input_files=[{k:v for k,v in r.items() if k!='orders'} for r in repl],results=results),repl

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('manifest','fitsdir','reference_audit','reference_orders','output','output_orders'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    with a.manifest.open(newline='') as f:rows=list(csv.DictReader(f))
    out,rs=run(rows,a.fitsdir,a.reference_audit,a.reference_orders)
    a.output.write_text(json.dumps(out,separators=(',',':'),allow_nan=False)+'\n')
    with a.output_orders.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['file','pair','era','order','band','nm','rv_m_s','snr'],lineterminator='\n')
        w.writeheader()
        for r in rs:
            for k,x in r['orders'].items():w.writerow(dict(file=r['l2filename'],pair=r['pair'],era=r['era'],order=k,**x))
    print(out['target'],out['mask'],out['nominal_rejected'])
    for s,d in out['results'].items():
        for k,v in d.items():print(s,k,v['status'],len(v['dates']),[len(x) for x in v['orders'].values()],v.get('means_m_s'),v.get('negative_pairs'))
