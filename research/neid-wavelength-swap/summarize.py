import argparse, csv, hashlib, json
from pathlib import Path
from statistics import mean

SAMPLES = ("hd", "tau", "hd_pre", "hd_post", "tau_pre", "tau_post", "tau25", "modified")
FIELDS = ("full_ms", "inner_ms", "center_ms")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path)
    p.add_argument("hd_cache",type=Path)
    p.add_argument("tau_cache",type=Path)
    a=p.parse_args()
    expected={}
    for folder,file,key in [
        ("neid-comb-upgrade-2024","audit.json","files"),
        ("neid-comb-replication","maintenance_result.json","input_files"),
        ("neid-comb-replication","autumn_exploratory_result.json","input_files")]:
        q=json.loads((a.repo/"research"/folder/file).read_text())
        for r in q[key]:
            if r["l2filename"] in expected and expected[r["l2filename"]] != r["sha256"]:
                raise ValueError("Conflicting hashes for "+r["l2filename"])
            expected[r["l2filename"]] = r["sha256"]
    used={}
    results={}
    with open("orders.csv","w",newline="") as f:
        cols=("sample","pair","early_file","late_file","order",*FIELDS,
              "null_ms","injected_ms","injected_negative_ms")
        w=csv.DictWriter(f,fieldnames=cols,lineterminator="\n");w.writeheader()
        for sample in SAMPLES:
            values=json.loads(Path(sample+".json").read_text())
            if not values:
                raise ValueError("Empty sample: "+sample)
            with open(sample+".csv",newline="") as m:
                keys={r["pair"] for r in csv.DictReader(m)}
            if set(values)!=keys:
                raise ValueError("Incomplete sample: "+sample)
            for pair,r in values.items():
                for name in r["inputs"]:
                    if name not in used:
                        cache=a.hd_cache if sample.startswith("hd") else a.tau_cache
                        with (cache/name).open("rb") as z:
                            used[name]=hashlib.file_digest(z,"sha256").hexdigest()
                        if used[name]!=expected[name]:
                            raise ValueError("FITS fingerprint mismatch: "+name)
                for order,data in r["orders"].items():
                    w.writerow(dict(sample=sample,pair=pair,early_file=r["inputs"][0],
                       late_file=r["inputs"][1],order=order,**{k:format(v,".9f") for k,v in data.items()}))
            vv=list(values.values())
            contrasts={k:[v["switch_vs_controls"][k] for v in vv] for k in FIELDS}
            results[sample]={"pairs":len(vv),"means_ms":{k:mean(v) for k,v in contrasts.items()},
                "ranges_ms":{k:[min(v),max(v)] for k,v in contrasts.items()},
                "band_means_ms":{k:{b:mean(v["band_means"][k][b] for v in vv)
                                    for b in ("blue","switch","red")} for k in FIELDS},
                "max_anchor_spread_ms":max(v["anchor_spread_ms"] for v in vv),
                "max_null_error_ms":max(abs(o["null_ms"]) for r in vv for o in r["orders"].values()),
                "max_injection_error_ms":max(max(abs(o["injected_ms"]-30),
                     abs(o["injected_negative_ms"]+30)) for r in vv for o in r["orders"].values()),
                "contrast_per_pair_ms":{n:v["switch_vs_controls"] for n,v in values.items()}}
    Path("summary.json").write_text(json.dumps({"samples":results,"fits_sha256":used},
        indent=2,allow_nan=False)+"\n")
    for k,r in results.items(): print(k,r["pairs"],r["means_ms"],r["ranges_ms"]["full_ms"],r["max_injection_error_ms"])
if __name__=="__main__":
    main()
