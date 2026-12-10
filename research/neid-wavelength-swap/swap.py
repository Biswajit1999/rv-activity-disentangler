#!/usr/bin/env python3
"""Same-exposure wavelength registration sensitivity; not a DRP CCF rebuild."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.table import Table
from scipy.ndimage import gaussian_filter1d, minimum_filter1d, percentile_filter
from scipy.optimize import minimize_scalar

C = 299_792_458.0
GROUPS = {
    "blue": tuple(range(138, 145)),
    "switch": tuple(range(125, 132)),
    "red": (99, 100, 101, 102, 104, 105, 106, 107, 108, 109, 110, 111),
}
ORDERS = tuple(sorted(sum(GROUPS.values(), ())))
IDX = [173 - o for o in ORDERS]

def read_exposure(row, cache, allow_modified=False):
    name = row["l2filename"]
    if Path(name).name != name:
        raise ValueError("Filename must be a basename")
    with fits.open(cache / name, memmap=True) as f:
        h, w = f[0].header, f["SCIWAVE"]
        if (h["E_VER"], h["OBJECT"], h["OBS-MODE"], h["OBSTYPE"],
            h["DRIFTFUN"], f["CCFS"].header["CCFMASK"]) != (
            row["swversion"], row["object"], "HR", "Sci", "dailymodel0",
            "G8_espresso.txt") or w.header["WAVECAL"] not in ({"LFCplusThAr", "LFCplusThArModified"} if allow_modified else {"LFCplusThAr"}):
            raise ValueError("Unexpected observing or calibration mode: " + name)
        if w.data.shape != (122, 9216) or w.header["CUNIT1"].lower() not in (
            "angstrom", "angstroms", "ang"):
            raise ValueError("Unexpected wavelength format: " + name)
        return tuple(np.asarray(f[x].data[IDX, :], dtype=float)
                     for x in ("SCIWAVE", "SCIFLUX", "SCIVAR"))

def velocity_grid(wave):
    return C * np.log(wave)

def order_sensitivity(native, flux, var, trial, bounds):
    """Estimate shift that best aligns identical flux in the two grids."""
    finite = np.isfinite(native)&np.isfinite(trial)&np.isfinite(flux)&np.isfinite(var)&(var>0)
    if not np.all(np.isfinite(native)&(native>0)&np.isfinite(trial)&(trial>0)):
        # Optional invalid edge pixels are dropped before fitting.
        valid_wave=np.flatnonzero(np.isfinite(native)&(native>0)&np.isfinite(trial)&(trial>0))
        if len(valid_wave)<6000 or np.any(np.diff(valid_wave)!=1):
            raise ValueError("Invalid or discontinuous wavelength support")
        a,b=valid_wave[0],valid_wave[-1]+1
        lo,hi=max(0,bounds[0]-a),min(b-a,bounds[1]-a)
        return order_sensitivity(native[a:b],flux[a:b],var[a:b],trial[a:b],(lo,hi))
    # Use the same normalised flux and variance in both systems.
    ix = np.arange(len(flux))
    if finite.sum()<5000:
        raise ValueError("Insufficient valid flux")
    fill = np.interp(ix, ix[finite], flux[finite])
    continuum = gaussian_filter1d(percentile_filter(fill,85,size=301), 35)
    ok = minimum_filter1d(finite.astype(np.uint8), size=21).astype(bool)&(continuum>0)
    y = gaussian_filter1d(fill / np.maximum(continuum, 1e-20), 1)
    weight = np.square(continuum[ok])/var[ok]  # cap individual pixel leverage
    weights = np.zeros(len(y))
    weights[ok] = np.minimum(weight, np.quantile(weight,.95))
    ok &= (ix>=bounds[0])&(ix<bounds[1])
    if ok.sum()<1200:
        raise ValueError("Insufficient fixed window")
    x = velocity_grid(native)
    q = velocity_grid(trial)
    if x[0]>x[-1]:
        x,q,y,ok,weights = (v[::-1] for v in (x,q,y,ok,weights))
    for g in (x,q):
        if np.any(np.diff(g)<=0):
            raise ValueError("Non-monotone wavelength grid")
    k = np.flatnonzero(ok)
    r = q[k]
    use = (r>x[0]+300)&(r<x[-1]-300)
    k,r = k[use],r[use]
    def score(v):
        delta = np.interp(r-v,x,y)-y[k]
        return np.dot(weights[k],delta*delta)
    fit = minimize_scalar(score,bounds=(-250,250),method="bounded",options={"xatol":1e-5})
    if not fit.success or abs(fit.x)>249:
        raise ValueError("Unconstrained velocity fit")
    return float(fit.x)

def run(pre,post):
    old=np.array(pre[0]); w,f,var=post
    j={o:i for i,o in enumerate(ORDERS)}
    # Fit a scalar from seven orders known to be ThAr-anchored in both eras.
    anchors = [np.median(velocity_grid(w[j[o],3000:6000]) -
                         velocity_grid(old[j[o],3000:6000])) for o in GROUPS["blue"]]
    reference = np.median(anchors)
    reg = old * np.exp(reference/C)
    result = {}
    for o in ORDERS:
        i=j[o]
        # For red comparison orders this is a diagnostic old-grid placebo,
        # not an assumption that their final grid was ThAr-anchored.
        args=(w[i], f[i], var[i])
        native_rv=order_sensitivity(*args,w[i],(1500,7500))
        injected_rv=order_sensitivity(*args,w[i]*np.exp(30/C),(1500,7500))
        injected_negative=order_sensitivity(*args,w[i]*np.exp(-30/C),(1500,7500))
        if max(abs(native_rv),abs(injected_rv-30),abs(injected_negative+30))>0.005:
            raise ValueError(f"Failed null/injection on order {o}")
        full=order_sensitivity(*args,reg[i],(1500,7500))
        inner=order_sensitivity(*args,reg[i],(3000,6000))
        grid=velocity_grid(np.median(reg[i,3000:6000]))-velocity_grid(np.median(w[i,3000:6000]))
        result[o]={"full_ms":full,"inner_ms":inner,"center_ms":float(grid),
                   "null_ms":native_rv,"injected_ms":injected_rv,"injected_negative_ms":injected_negative}
    means={k:{b:float(np.mean([result[o][k] for o in orders])) for b,orders in GROUPS.items()}
           for k in ("full_ms","inner_ms","center_ms")}
    contrasts={k:d["switch"]-(d["blue"]+d["red"])/2 for k,d in means.items()}
    return {"orders":result,"band_means":means,"switch_vs_controls":contrasts,
            "anchor_spread_ms":float(np.ptp(anchors))}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("cache",type=Path)
    p.add_argument("out",type=Path);p.add_argument("--download",action="store_true")
    p.add_argument("--allow-modified",action="store_true",help="Use only for a separately labelled stress manifest")
    a=p.parse_args()
    with a.manifest.open(newline="") as f: rows=list(csv.DictReader(f))
    a.cache.mkdir(parents=True,exist_ok=True)
    missing = sorted({(r["l2filename"],r["l2filepath"]) for r in rows
                      if not (a.cache/r["l2filename"]).is_file()})
    if missing and a.download:
        from nexsci_rv import NEIDArchive
        NEIDArchive().download(Table(rows=missing,names=["l2filename","l2filepath"]),
            data_level="l2",outdir=str(a.cache),workers=8)
    pairs={}
    for r in rows:
        pair=pairs.setdefault(r["pair"],{})
        if r["era"] in pair:
            raise ValueError("Duplicate exposure era")
        pair[r["era"]]=r
    results={}
    for id, q in pairs.items():
        result=run(*(read_exposure(q[e],a.cache,a.allow_modified) for e in ("pre","post")))
        results[id]={"inputs":[q[e]["l2filename"] for e in ("pre","post")],**result}
        a.out.write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")
        print(id,result["switch_vs_controls"],flush=True)

if __name__=="__main__":
    main()
