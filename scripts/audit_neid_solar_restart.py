#!/usr/bin/env python3
"""Audit published Ford et al. NEID solar run levels; no independent RV fit."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, median

DATA = Path(__file__).resolve().parents[1] / 'research' / 'neid-solar-restart'
SOURCE = 'https://doi.org/10.5281/zenodo.13363762'
PINS = {
    'order_weights.csv': '0567d892690021defe79755b6c188e27',
    'run_offsets.csv': '08d96f652f880b13dc7fe34e54856d56',
}
BLUE = (123, 157)
ANCHOR = (98, 112)
UNSTABLE = (113, 118)

def table(path):
    raw = path.read_bytes()
    if hashlib.md5(raw).hexdigest() != PINS[path.name]:
        raise ValueError(f'Unexpected input checksum: {path.name}')
    return list(csv.DictReader(raw.decode('utf-8').splitlines())), hashlib.sha256(raw).hexdigest()

def group(rows, edges, positive_only=True):
    return [r for r in rows if edges[0] <= r['order'] <= edges[1]
            and (r['weight'] > 0 or not positive_only)]

def combine(rows, method):
    v = [r['delta_m_s'] for r in rows]
    if method == 'equal':
        return mean(v)
    if method == 'median':
        return median(v)
    if method == 'trim_10pct':
        n = max(1, len(v) // 10)
        return mean(sorted(v)[n:-n])
    if method == 'published_weight':
        return sum(r['weight'] * r['delta_m_s'] for r in rows) / sum(r['weight'] for r in rows)
    raise ValueError(method)

def contrast(blue, anchor, method):
    return combine(blue, method) - combine(anchor, method)

def analyse(directory):
    orders, order_hash = table(directory / 'order_weights.csv')
    runs, run_hash = table(directory / 'run_offsets.csv')
    physical = [int(r['order_phys']) for r in orders]
    if len(physical) != len(set(physical)) or physical != sorted(physical, reverse=True):
        raise ValueError('Unexpected order index layout')
    if [r['run'] for r in runs] != ['1', '2']:
        raise ValueError('Expected runs 1 and 2')
    vectors = [json.loads(r['order_offsets']) for r in runs]
    if any(len(v) != len(orders) for v in vectors):
        raise ValueError('Order vector length mismatch')
    # Use labelled order rows to validate association before reading the array.
    mismatches = [
        max(abs(v-float(x[f'offset_run_{j}'])) for v,x in zip(vec, orders))
        for j,vec in enumerate(vectors,1)
    ]
    if not all(v < 0.03 for v in mismatches):
        raise ValueError('Unlabelled arrays do not agree with labelled order levels')
    rows = [dict(order=o, delta_m_s=vectors[0][i]-vectors[1][i],
                 weight=float(x['weights_interday']))
            for i,(o,x) in enumerate(zip(physical, orders))]
    if not all(math.isfinite(r['delta_m_s']) and math.isfinite(r['weight']) and r['weight'] >= 0 for r in rows):
        raise ValueError('Invalid velocity or weight')
    blue, anchor = group(rows, BLUE), group(rows, ANCHOR)
    if min(len(blue),len(anchor)) < 5 or group(rows, UNSTABLE):
        raise ValueError('Unexpected anchor, blue, or unstable-order support')
    methods = ['equal','median','trim_10pct','published_weight']
    jack = [contrast(blue[:i]+blue[i+1:],anchor,'equal') for i in range(len(blue))]
    jack += [contrast(blue,anchor[:i]+anchor[i+1:],'equal') for i in range(len(anchor))]
    run1,run2 = [float(r['offset']) for r in runs]
    return {
        'source': SOURCE, 'input_sha256': dict(order_weights=order_hash, run_offsets=run_hash),
        'definition': 'mean of per-order Run 1-minus-Run 2 in blue, less the corresponding LFC anchor',
        'anchor_level_difference_m_s': run1-run2,
        'run_dates': [{k:r[k] for k in ('run','date_start','date_stop')} for r in runs],
        'label_crosscheck_max_abs_m_s': mismatches,
        'blue_orders': [r['order'] for r in blue],
        'anchor_orders': [r['order'] for r in anchor],
        'blue_zero_weight_orders': [r['order'] for r in group(rows,BLUE,False) if not r['weight']],
        'unstable_zero_weight_orders': [r['order'] for r in group(rows,UNSTABLE,False)],
        'blue_minus_anchor_m_s': {m:contrast(blue,anchor,m) for m in methods},
        'equal_weight_leave_one_order_range_m_s': [min(jack),max(jack)],
        'equal_weight_include_zero_weight_band_orders_m_s': contrast(group(rows,BLUE,False),group(rows,ANCHOR,False),'equal'),
        'orders':rows,
    }

def write_svg(out, result):
    rows=[r for r in result['orders'] if r['weight']>0]
    anchor=set(result['anchor_orders']); blue=set(result['blue_orders'])
    a=mean(r['delta_m_s'] for r in rows if r['order'] in anchor)
    selected=[r for r in rows if r['order'] in anchor|blue]
    x=lambda o: 62+(o-95)*10.6
    y=lambda v: 307-(v+10)*3.25
    dots=''.join(f'<circle cx="{x(r["order"]):.1f}" cy="{y(r["delta_m_s"]-a):.1f}" r="3.5" fill="{ "#161616" if r["order"] in blue else "#777" }"/>' for r in selected)
    ticks=''.join(f'<text x="{x(o):.1f}" y="335" text-anchor="middle">{o}</text>' for o in range(100,156,10))
    labels=''.join(f'<text x="48" y="{y(v)+4:.1f}" text-anchor="end">{v}</text>' for v in (0,10,20,30,40,50,60))
    out.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="760" height="410" viewBox="0 0 760 410" role="img" aria-label="Published NEID solar order offsets relative to the comb anchor"><rect width="760" height="410" fill="white"/><g fill="#202020" font-family="sans-serif" font-size="13"><text x="30" y="31" font-size="20">NEID solar calibration: 2022 restart</text><text x="30" y="55">Published fitted order levels, Run 1 minus Run 2, relative to the equal-weight comb anchor</text><path d="M62 315H725 M62 315V75" stroke="#222" fill="none"/><path d="M62 {y(0)}H725" stroke="#999" stroke-dasharray="4 4"/>{dots}{ticks}{labels}<text x="385" y="357" text-anchor="middle">Physical echelle order (higher order is bluer)</text><text x="15" y="207" text-anchor="middle" transform="rotate(-90 15 207)">Relative offset (m/s)</text><text x="70" y="386" fill="#666">Gray: comb anchor (98–112)   •   Black: blue band (123–157)   •   Positive-weight orders only</text></g></svg>\n')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--inputs',type=Path,default=DATA)
    p.add_argument('--outdir',type=Path,default=DATA)
    args=p.parse_args()
    args.outdir.mkdir(parents=True,exist_ok=True)
    result=analyse(args.inputs)
    (args.outdir/'audit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    write_svg(args.outdir/'audit.svg',result)
    print(json.dumps({k:result[k] for k in ('blue_minus_anchor_m_s','equal_weight_leave_one_order_range_m_s')},indent=2))
if __name__ == '__main__':
    main()
