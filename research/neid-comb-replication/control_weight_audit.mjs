// AI-assisted descriptive sensitivity audit, 2026-12-08.
// Fixed comparison bands and dates; blue weight in [0,1], red weight 1-w.
// Endpoint negativity implies negativity for any convex weight. No statistical
// independence, significance or causal calibration claim. No FITS re-download.
// Run node research/neid-comb-replication/control_weight_audit.mjs
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
function analyze(panel) {
  const rows=panel.pair_m_s ?? panel.pair_diagnostics_m_s;
  if(!rows || !Array.isArray(panel.dates)) throw Error("missing pair ledger");
  const ids=Object.keys(rows).sort();
  if(!ids.length || new Set(panel.dates).size!==ids.length ||
      ids.join(",")!==[...panel.dates].sort().join(",")) throw Error("date mismatch");
  const vals=ids.map(id=>{
    const r=rows[id];
    const x=r.switch_minus_blue, y=r.switch_minus_red;
    if(![x,y,r.blue_minus_red_control,r.switch_minus_mean_controls].every(Number.isFinite)
      || Math.abs(y-x-r.blue_minus_red_control)>1e-8
      || Math.abs((x+y)/2-r.switch_minus_mean_controls)>1e-8) throw Error("contrast identity");
    return {x,y};
  });
  const mean=arr=>arr.reduce((s,v)=>s+v,0)/arr.length;
  const weights=[0,.25,.5,.75,1];
  return {status:panel.status,n:vals.length,
    weights:weights.map(w=>{
      const v=vals.map(r=>w*r.x+(1-w)*r.y);
      return {blue_weight:w,mean_m_s:mean(v),negative_pairs:v.filter(x=>x<0).length};
    }),
    all_pairs_negative_for_any_convex_weight:vals.every(r=>r.x<0&&r.y<0),
    mean_control_difference_m_s:mean(vals.map(r=>r.y-r.x))};
}
function selfTest(assert) {
  const p={dates:["a","b"],status:"synthetic",pair_m_s:{
    a:{switch_minus_blue:-4,switch_minus_red:-2,blue_minus_red_control:2,switch_minus_mean_controls:-3},
    b:{switch_minus_blue:-2,switch_minus_red:2,blue_minus_red_control:4,switch_minus_mean_controls:0}}};
  const r=analyze(p);
  assert.equal(r.weights[0].mean_m_s,0);
  assert.equal(r.weights[2].mean_m_s,-1.5);
  assert.equal(r.weights[4].mean_m_s,-3);
  assert.equal(r.all_pairs_negative_for_any_convex_weight,false);
  assert.equal(r.weights[2].negative_pairs,1);
  assert.throws(()=>analyze({...p,dates:["a","a"]}));
  assert.throws(()=>analyze({...p,pair_m_s:{...p.pair_m_s,a:{...p.pair_m_s.a,blue_minus_red_control:0}}}));
}
function run(a,b) {
  const x=a.results["30"], y=b.results["30"];
  const panels={reference:x.frozen_reference,maintenance:x.frozen_replication,
    nominal_2025:y.frozen_replication,modified_2025:b.modified_header_sensitivity};
  const support=JSON.stringify(x.frozen_reference.orders);
  if(Object.values(panels).some(p=>JSON.stringify(p.orders)!==support)) throw Error("support mismatch");
  return Object.fromEntries(Object.entries(panels).map(([k,p])=>[k,analyze(p)]));
}

selfTest(assert);
function read(file,expected) {
  const bytes=readFileSync(new URL(file,import.meta.url));
  const blob=createHash("sha1").update("blob "+bytes.length+"\0").update(bytes).digest("hex");
  if(blob!==expected) throw Error("input blob mismatch "+file);
  return JSON.parse(bytes.toString("utf8"));
}
const a=read("maintenance_result.json","64317758ddee3f945d467bf52dfc08c41b44d266");
const b=read("autumn_exploratory_result.json","e93187dab5fa3a1fdd42f789765c93a4c035879d");
console.log(JSON.stringify(run(a,b),null,2));
