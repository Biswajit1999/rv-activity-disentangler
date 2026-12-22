// NEID same-exposure cadence averaging experiment. Run: node scripts/neid_cadence_averaging.cjs
// Data: public/data/neid-solar-2459700-2459713.json, blob 46c77b1a280925dc52a53ef2de973b72aefcf69d.
// Search 2026-12-22: NEID solar feed p-mode cadence/binning, DOI 10.3847/1538-3881/ac5622,
// archive https://neid.ipac.caltech.edu/help_solar.php. Binning is established practice.
// This experiment isolates within-date scatter in the retained four-date sample;
// uses identical underlying exposures for all scales, nonoverlapping 8-exposure parent blocks,
// max gap 3 min (2 min sensitivity), archive quality gates and 10/200/400 SNR.
// All blocks from each date are centered on that date's mean at each scale.
// Bootstrap resamples parent blocks within each UTC date; descriptive conditional intervals,
// not independent nightly or instrument-stability uncertainties. Formal errors and solar
// variability are not separated. The 8-exposure parent requirement changes selection.
// Coding assistance disclosed; five deterministic checks run on the real data.
function run(records){
 const accepted=records.filter(p=>p.archiveFlag===0&&p.uncertaintyMetersPerSecond>0&&p.uncertaintyMetersPerSecond<10&&p.snr>=10&&Number.isFinite(p.rvMetersPerSecond)&&Number.isFinite(p.bjd));
 function group(cut,gap){
  const data=accepted.filter(p=>p.snr>=cut).sort((a,b)=>a.bjd-b.bjd),segments=[];let current=[];
  for(const p of data){const prev=current[current.length-1];if(prev&&(p.timestampUtc.slice(0,10)!==prev.timestampUtc.slice(0,10)||(p.bjd-prev.bjd)*1440>gap)){segments.push(current);current=[]}current.push(p)}if(current.length)segments.push(current);
  const blocks=[];for(const s of segments)for(let i=0;i+8<=s.length;i+=8)blocks.push(s.slice(i,i+8));return {blocks,eligible:data.length,segments:segments.length}
 }
 function rms(blocks,k){
  const days=new Map();for(const block of blocks){const day=block[0].timestampUtc.slice(0,10);if(!days.has(day))days.set(day,[]);for(let j=0;j<8;j+=k)days.get(day).push(block.slice(j,j+k).reduce((s,r)=>s+r.rvMetersPerSecond,0)/k)}
  let s=0,n=0;const perDay=[];for(const [day,v] of days){const m=v.reduce((x,y)=>x+y,0)/v.length,ss=v.reduce((x,y)=>x+(y-m)**2,0);s+=ss;n+=v.length;perDay.push({day,n:v.length,rms:Math.sqrt(ss/v.length)})}return {rms:Math.sqrt(s/n),n,perDay}
 }
 function rng(seed){return ()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
 function quantile(a,p){const v=[...a].sort((x,y)=>x-y);return v[Math.floor(p*(v.length-1))]}
 function scenario(cut,gap){
  const {blocks,eligible,segments}=group(cut,gap);if(!blocks.length)return {cut,gap,eligible,segments,nBlocks:0};const byDay=new Map();for(const b of blocks){const key=b[0].timestampUtc.slice(0,10);if(!byDay.has(key))byDay.set(key,[]);byDay.get(key).push(b)}
  const rand=rng(20261222),draws=Array.from({length:1000},()=>[...byDay.values()].flatMap(g=>g.map(()=>g[Math.floor(rand()*g.length)])));
  const base=rms(blocks,1).rms;
  const scales=[1,2,4,8].map(k=>{const a=rms(blocks,k),ci=draws.map(b=>rms(b,k).rms);return {exposures:k,...a,relativeToWhite:base>0?a.rms*Math.sqrt(k)/base:null,bootstrap95:[quantile(ci,.025),quantile(ci,.975)]}});
  return {cut,gap,eligible,segments,nBlocks:blocks.length,nMatched:8*blocks.length,days:[...byDay].map(([date,b])=>({date,blocks:b.length})),scales}
 }
 const checks=[];
 const assert=(ok,n)=>{if(!ok)throw Error(n);checks.push(n)};
 assert(accepted.length===635,"published selection reproduced");
 const scenarios=[scenario(10,3),scenario(200,3),scenario(400,3),scenario(10,2),scenario(400,2)];
 assert(scenarios.filter(s=>s.nBlocks).every(s=>s.scales.every(t=>t.n*t.exposures===s.nMatched)),"identical underlying exposures at each bin size");
 assert(scenarios.every(s=>s.nMatched===undefined||s.nMatched<=s.eligible),"no fabricated or duplicated exposures");
 const constant=Array.from({length:8},(_,i)=>({timestampUtc:"2022-01-01",rvMetersPerSecond:4}));assert(rms([constant],4).rms===0,"constant signal zero scatter");
 const blocks=group(10,3).blocks;assert(blocks.every(b=>b.length===8&&b.every((p,i)=>i===0||(p.timestampUtc.slice(0,10)===b[0].timestampUtc.slice(0,10)&&(p.bjd-b[i-1].bjd)*1440<=3))),"contiguous same-date parent blocks");
 return {accepted:accepted.length,checks,scenarios}
}
if(require.main===module)console.log(JSON.stringify(run(require("../public/data/neid-solar-2459700-2459713.json").records),null,2));
module.exports={run};
