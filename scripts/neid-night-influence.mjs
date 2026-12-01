// Robustness audit of the retained NEID solar RV metadata.
// Run: node scripts/neid-night-influence.mjs
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";

const median = x => {
  const sorted = [...x].sort((a,b) => a-b);
  const m = Math.floor(sorted.length/2);
  return sorted.length % 2 ? sorted[m] : (sorted[m-1]+sorted[m])/2;
};
export function describe(values) {
  if (!values.length || values.some(x => !Number.isFinite(x))) throw new Error("Expected finite nonempty sample");
  const mean = values.reduce((a,b)=>a+b,0)/values.length;
  const center = median(values);
  return {n:values.length, mean_mps:mean, rms_mps:Math.sqrt(values.reduce((s,x)=>s+(x-mean)**2,0)/values.length),
    median_mps:center, scaled_mad_mps:1.4826*median(values.map(x=>Math.abs(x-center)))};
}
export function audit(payload) {
  if (!Array.isArray(payload.records)) throw new Error("Missing records");
  const accepted = payload.records.filter(r => r.analysisPass === true);
  if (accepted.some(r=>!Number.isFinite(r.bjd)||!Number.isFinite(r.rvRelativeMetersPerSecond)||!/^\d{4}-\d{2}-\d{2}/.test(r.timestampUtc))) throw new Error("Invalid accepted observation");
  const group = new Map();
  for (const r of accepted) {
    const day=r.timestampUtc.slice(0,10);
    if (!group.has(day)) group.set(day,[]);
    group.get(day).push(r.rvRelativeMetersPerSecond);
  }
  if (group.size<2) throw new Error("Need at least two UTC dates");
  const all=accepted.map(r=>r.rvRelativeMetersPerSecond);
  const full=describe(all);
  const nights=[...group.keys()].sort().map(date=>{
    const values=group.get(date);
    const other=accepted.filter(r=>r.timestampUtc.slice(0,10)!==date).map(r=>r.rvRelativeMetersPerSecond);
    const stats=describe(values), omitted=describe(other);
    return {date,...stats,omit_date:omitted,omit_rms_ratio: full.rms_mps>0?omitted.rms_mps/full.rms_mps:null};
  });
  const within=nights.reduce((s,r)=>s+r.n*r.rms_mps**2,0)/all.length;
  const between=nights.reduce((s,r)=>s+r.n*(r.mean_mps-full.mean_mps)**2,0)/all.length;
  const residual=full.rms_mps**2-within-between;
  if (Math.abs(residual)>1e-9*Math.max(1,full.rms_mps**2)) throw new Error("Variance identity failed");
  return {accepted:all.length,utc_dates:group.size,bjd_floor_groups:new Set(accepted.map(r=>Math.floor(r.bjd))).size,
    full,nights,within_variance_mps2:within,between_variance_mps2:between,
    between_fraction:full.rms_mps>0?between/full.rms_mps**2:null,variance_identity_residual_mps2:residual};
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const input=new URL("../public/data/neid-solar-2459700-2459713.json",import.meta.url);
  const raw=readFileSync(input);
  console.log(JSON.stringify({input_sha256:createHash("sha256").update(raw).digest("hex"),...audit(JSON.parse(raw))},null,2));
}
