"""Compare the wavelength fingerprints and record dependence on shared files."""
import argparse,html,json
from pathlib import Path
from statistics import correlation,mean

KEY='switch_minus_mean_controls'
def summarize(maintenance,later):
    a=maintenance['results']['30']
    b=later['modified_header_sensitivity']
    ref,mid,end=a['frozen_reference'],a['frozen_replication'],b
    support=ref['orders']
    if any(x['status']!='exploratory' or x['orders']!=support for x in (ref,mid,end)):
        raise ValueError('Require same fixed bands in all three reported panels')
    patterns={k:v['switched_order_vs_controls_m_s'] for k,v in
              [('HD 185144 spring',ref),('Tau Ceti 2024 maintenance',mid),('Tau Ceti 2025 after refit',end)]}
    ids=sorted(patterns['HD 185144 spring'],key=int)
    if any(set(x)!=set(ids) for x in patterns.values()):raise ValueError('order mismatch')
    cor={}
    first=patterns['HD 185144 spring']
    for label,x in list(patterns.items())[1:]:
        f=lambda ks:correlation([first[k] for k in ks],[x[k] for k in ks])
        leave=[f([k for k in ids if k!=skip]) for skip in ids]
        cor[label]={'pearson_r_descriptive':f(ids),'leave_one_order_range':[min(leave),max(leave)]}
    overlap=sorted({r['sha256'] for r in maintenance['input_files']}&{r['sha256'] for r in later['input_files']})
    nom=later['results']['30']['frozen_replication']
    return {'reference_support':support,'orders':ids,'contrasts':
            {k:{'n':len(x['dates']),'mean_m_s':x['means_m_s'][KEY],'negative_pairs':x['negative_pairs']}
             for k,x in [('HD 185144 spring',ref),('Tau Ceti 2024 maintenance',mid),('Tau Ceti 2025 after refit',end)]},
            'order_fingerprint_m_s':patterns,'correlations_against_HD185144':cor,'shared_tau_ceti_files':overlap,
            'tau_2025_nominal_descriptive_m_s':mean(q[KEY] for q in nom['pair_diagnostics_m_s'].values())}

def svg(data):
    a=[]
    def x(i):return 86+98*i
    def y(a):return 80+(3-a)*13.3
    for q in (0,-4,-8,-12,-16):
        p=y(q);a.append(f'<path d="M74 {p:.1f}H700" stroke="#dddddd"/><text x="62" y="{p+4:.1f}" text-anchor="end">{q}</text>')
    for i,k in enumerate(data['orders']):a.append(f'<text x="{x(i)}" y="361" text-anchor="middle">{k}</text>')
    for j,(label,pattern) in enumerate(data['order_fingerprint_m_s'].items()):
        positions=[(x(i),y(pattern[k])) for i,k in enumerate(data['orders'])]
        shade=['#161616','#595959','#888888'][j]
        dash=['','stroke-dasharray="6 4"','stroke-dasharray="2 4"'][j]
        encoded=' '.join(f'{u},{v:.1f}' for u,v in positions)
        a.append(f'<polyline points="{encoded}" stroke="{shade}" stroke-width="2.2" {dash} fill="none"/>')
        for u,v in positions:a.append(f'<circle cx="{u}" cy="{v:.1f}" r="3" fill="{shade}"/>')
        q=412+19*j;a.append(f'<path d="M85 {q}h27" stroke="{shade}" stroke-width="2.4" {dash}/><text x="122" y="{q+4}">{html.escape(label)}</text>')
    return '<svg xmlns="http://www.w3.org/2000/svg" width="740" height="467" viewBox="0 0 740 467" role="img" aria-label="Cross-era order contrasts for HD 185144 and Tau Ceti"><rect width="740" height="467" fill="white"/><g font-family="sans-serif" font-size="13" fill="#202020"><text x="35" y="30" font-size="20">NEID comb-era changes: a shared order pattern</text><text x="35" y="53">Relative to the same two comparison bands; earlier minus later</text>'+''.join(a)+'<text x="387" y="385" text-anchor="middle">Physical echelle order</text><text x="16" y="224" text-anchor="middle" transform="rotate(-90 16 224)">Order contrast (m/s)</text></g></svg>\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('maintenance','later','out','plot'):p.add_argument(k,type=Path)
    a=p.parse_args()
    r=summarize(json.loads(a.maintenance.read_text()),json.loads(a.later.read_text()))
    a.out.write_text(json.dumps(r,indent=2,allow_nan=False)+'\n')
    a.plot.write_text(svg(r))
