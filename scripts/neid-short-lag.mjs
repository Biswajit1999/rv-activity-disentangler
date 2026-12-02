// Fixed-pair short-lag diagnostic for public NEID metadata.
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
export function audit(payload){
 const rows=payload.records.filter(r=>r.analysisPass===true);
 if(rows.length!==payload.selection.accepted||rows.some(r=>![r.bjd,r.rvMetersPerSecond,r.snr,r.uncertaintyMetersPerSecond].every(Number.isFinite)||r.uncertaintyMetersPerSecond<=0||r.snr<10||!r.timestampUtc||r.archiveFlag!==0))throw Error("Invalid accepted sample");
 if(new Set(rows.map(r=>r.filename)).size!==rows.length)throw Error("Duplicate exposure identifiers");
 const median=a=>{if(!a.length)return null;const b=[...a].sort((x,y)=>x-y),i=Math.floor(b.length/2);return b.length%2?b[i]:(b[i-1]+b[i])/2};
 const groups=new Map();for(const r of rows){const day=r.timestampUtc.slice(0,10);if(!groups.has(day))groups.set(day,[]);groups.get(day).push(r);}
 const dates=[...groups].sort(([a],[b])=>a.localeCompare(b)).map(([date,items])=>{
 items.sort((a,b)=>a.bjd-b.bjd);const pairs=[];
 for(let i=0;i+1<items.length;i+=2){const a=items[i],b=items[i+1],lag=(b.bjd-a.bjd)*86400;if(lag<60||lag>180)continue;const delta=Math.abs(b.rvMetersPerSecond-a.rvMetersPerSecond);pairs.push({lag,delta,min_snr:Math.min(a.snr,b.snr),normalized:delta/Math.hypot(a.uncertaintyMetersPerSecond,b.uncertaintyMetersPerSecond)});}
 const cuts=[10,100,200,400].map(snr=>{const p=pairs.filter(r=>r.min_snr>=snr);return {snr_min:snr,n_pairs:p.length,median_lag_seconds:median(p.map(r=>r.lag)),median_abs_delta_over_sqrt2_mps:median(p.map(r=>r.delta/Math.SQRT2)),median_abs_delta_over_formal_error:median(p.map(r=>r.normalized)),adequate:p.length>=10}});
 return {date,n_exposures:items.length,n_fixed_pairs:pairs.length,cuts};
 });
 return {source:"public/data/neid-solar-2459700-2459713.json",query_sha256:payload.source.querySha256,accepted:rows.length,lag_seconds:[60,180],minimum_pairs:10,dates,scope:"Fixed disjoint adjacent pairs within UTC date, then nested endpoint SNR cuts. Descriptive only; no independent instrument comparison, causal inference, or inference from correlated exposures."};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){console.log(JSON.stringify(audit(JSON.parse(readFileSync(new URL("../public/data/neid-solar-2459700-2459713.json",import.meta.url),"utf8"))),null,2));}
