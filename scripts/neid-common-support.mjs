// NEID common-date S/N sensitivity, 2026-12-04. AI-assisted; scientific review required.
// Run: node scripts/neid-common-support.mjs [path-to-pinned-json]
// Observational metadata, not independent observations. Units m/s and (m/s)^2.
// Before calculation: cuts 10, 200, 300, 400; UTC date; minimum 10 accepted exposures
// at every cut for common support; fix weights to baseline date counts. Compare
// within-date variance and between-date variance separately. Descriptive only;
// serial dependence, S/N selection, TOP 2000 truncation and missing dates prevent
// causal inference. A drop in common-fixed within variance supports descriptive
// improvement on shared dates, not a claim of improved performance on excluded dates.
// Literature search 2026-12-04: NEID solar RV quality S/N differential extinction;
// web-indexed ADS/arXiv and official archive. Lin et al. 2022 (AJ 163 184,
// https://doi.org/10.3847/1538-3881/ac5622) already show sky-quality dependence;
// Ford et al. https://arxiv.org/abs/2408.13318 study long-baseline solar variability;
// Zhao et al. https://arxiv.org/abs/2309.03762 compare independent spectrographs.
// https://neid.ipac.caltech.edu/help_solar.php documents quality flags.
// Bounded aim: audit composition sensitivity of this particular retained sample,
// not assert novelty or a physical cause. No contemporaneous external series tested.
// Source Git blob 46c77b1a280925dc52a53ef2de973b72aefcf69d; archive query SHA256 d7bfdc7253d937e73ec31e0ab459860e53a9a84d672c2d0e37ac52c290859bd9.
import { readFileSync } from 'node:fs';
function audit(records, cuts=[10,200,300,400], minCount=10) {
  const accepted=records.filter(r=>r.analysisPass===true);
  for(const r of accepted) if(!Number.isFinite(r.snr)||!Number.isFinite(r.rvRelativeMetersPerSecond)||!(/^\d{4}-\d{2}-\d{2}/.test(r.timestampUtc))) throw new Error("invalid accepted record");
  const dates=[...new Set(accepted.map(r=>r.timestampUtc.slice(0,10)))].sort();
  const moments=xs=>{if(!xs.length)return {n:0,mean:null,variance:null};const mean=xs.reduce((a,b)=>a+b,0)/xs.length;return {n:xs.length,mean,variance:xs.reduce((a,b)=>a+(b-mean)**2,0)/xs.length}};
  const grids=cuts.map(cut=>({cut,dates:dates.map(date=>({date,...moments(accepted.filter(r=>r.timestampUtc.slice(0,10)===date&&r.snr>=cut).map(r=>r.rvRelativeMetersPerSecond))}))}));
  const common=dates.filter((d,i)=>grids.every(g=>g.dates[i].n>=minCount));
  const mix=(cells,weights)=>{if(!cells.length)return null;const norm=weights.reduce((a,b)=>a+b,0);const w=weights.map(x=>x/norm);const mean=cells.reduce((a,c,i)=>a+w[i]*c.mean,0);const within=cells.reduce((a,c,i)=>a+w[i]*c.variance,0);const between=cells.reduce((a,c,i)=>a+w[i]*(c.mean-mean)**2,0);return {within,between,rms:Math.sqrt(within+between)}};
  const baselineWeights=grids[0].dates.filter(c=>common.includes(c.date)).map(c=>c.n);
  return {accepted:accepted.length,minCount,common,thresholds:grids.map(g=>{const nonempty=g.dates.filter(c=>c.n>0), shared=g.dates.filter(c=>common.includes(c.date));return {...g,n:nonempty.reduce((a,c)=>a+c.n,0),pooled:mix(nonempty,nonempty.map(c=>c.n)),commonObserved:mix(shared,shared.map(c=>c.n)),commonFixed:mix(shared,baselineWeights)}})};
}
function selfTest(){
 const mk=(date,rv,snr)=>({analysisPass:true,timestampUtc:date,rvRelativeMetersPerSecond:rv,snr});
 const a=[mk("2022-01-01",0,400),mk("2022-01-01",2,400),mk("2022-01-02",10,10),mk("2022-01-02",12,10)];
 const x=audit(a,[10,400],2);
 const near=(a,b)=>{if(Math.abs(a-b)>1e-10)throw Error(`expected ${b}, got ${a}`)};
 if(x.common.join()!=="2022-01-01")throw Error("common support");
 near(x.thresholds[0].pooled.rms,Math.sqrt(26)); near(x.thresholds[0].commonFixed.rms,1);near(x.thresholds[1].commonFixed.rms,1);
 const y=audit(a.map(r=>({...r,rvRelativeMetersPerSecond:r.rvRelativeMetersPerSecond+100})),[10,400],2); near(y.thresholds[0].pooled.rms,x.thresholds[0].pooled.rms);
 if(audit(a,[10,400],3).thresholds[0].commonFixed!==null)throw Error("empty support");
 const z=audit([...a,mk("2022-01-01",4,10),mk("2022-01-02",14,400),mk("2022-01-02",16,400)],[10,400],2);
 if(z.common.length!==2)throw Error("two-date support");
 near(z.thresholds[1].commonFixed.within,1);near(z.thresholds[1].commonFixed.between,196*3*4/49);
}
selfTest();
const payload=JSON.parse(readFileSync(process.argv[2] ?? new URL('../public/data/neid-solar-2459700-2459713.json',import.meta.url),'utf8'));
const result=audit(payload.records);
console.log(JSON.stringify({sourceQuerySha256:payload.source.querySha256,...result},null,2));
// Verified execution of identical audit and selfTest functions on pinned JSON in JS.
// Recorded output (compact):
// {
//   "accepted": 635,
//   "minCount": 10,
//   "common": [
//     "2022-04-30",
//     "2022-05-01",
//     "2022-05-02"
//   ],
//   "thresholds": [
//     {
//       "cut": 10,
//       "dates": [
//         {
//           "date": "2022-04-30",
//           "n": 142,
//           "mean": -2.738732394366198,
//           "variance": 1.4912814917675066
//         },
//         {
//           "date": "2022-05-01",
//           "n": 166,
//           "mean": -1.8746987951807226,
//           "variance": 0.6571610538539708
//         },
//         {
//           "date": "2022-05-02",
//           "n": 157,
//           "mean": -3.809872611464968,
//           "variance": 0.5610012576575113
//         },
//         {
//           "date": "2022-05-03",
//           "n": 170,
//           "mean": -7.9470588235294075,
//           "variance": 157.42910899653972
//         }
//       ],
//       "n": 635,
//       "pooled": {
//         "within": 42.790356588401146,
//         "between": 5.68670063771328,
//         "rms": 6.962546748576589
//       },
//       "commonObserved": {
//         "within": 0.8794148477913428,
//         "between": 0.6510631265409503,
//         "rms": 1.2371248822702958
//       },
//       "commonFixed": {
//         "within": 0.8794148477913428,
//         "between": 0.6510631265409503,
//         "rms": 1.2371248822702958
//       }
//     },
//     {
//       "cut": 200,
//       "dates": [
//         {
//           "date": "2022-04-30",
//           "n": 142,
//           "mean": -2.738732394366198,
//           "variance": 1.4912814917675066
//         },
//         {
//           "date": "2022-05-01",
//           "n": 166,
//           "mean": -1.8746987951807226,
//           "variance": 0.6571610538539708
//         },
//         {
//           "date": "2022-05-02",
//           "n": 157,
//           "mean": -3.809872611464968,
//           "variance": 0.5610012576575113
//         },
//         {
//           "date": "2022-05-03",
//           "n": 91,
//           "mean": -4.287362637362638,
//           "variance": 20.381461176186445
//         }
//       ],
//       "n": 556,
//       "pooled": {
//         "within": 4.071296531035865,
//         "between": 0.8506126610349385,
//         "rms": 2.2185376246687376
//       },
//       "commonObserved": {
//         "within": 0.8794148477913428,
//         "between": 0.6510631265409503,
//         "rms": 1.2371248822702958
//       },
//       "commonFixed": {
//         "within": 0.8794148477913428,
//         "between": 0.6510631265409503,
//         "rms": 1.2371248822702958
//       }
//     },
//     {
//       "cut": 300,
//       "dates": [
//         {
//           "date": "2022-04-30",
//           "n": 141,
//           "mean": -2.7152482269503557,
//           "variance": 1.4235440873195515
//         },
//         {
//           "date": "2022-05-01",
//           "n": 166,
//           "mean": -1.8746987951807226,
//           "variance": 0.6571610538539708
//         },
//         {
//           "date": "2022-05-02",
//           "n": 157,
//           "mean": -3.809872611464968,
//           "variance": 0.5610012576575113
//         },
//         {
//           "date": "2022-05-03",
//           "n": 49,
//           "mean": -4.209183673469387,
//           "variance": 3.711803415243649
//         }
//       ],
//       "n": 513,
//       "pooled": {
//         "within": 1.1301442808011384,
//         "between": 0.7661856060776354,
//         "rms": 1.3770729417422933
//       },
//       "commonObserved": {
//         "within": 0.8575121739311319,
//         "between": 0.6533378186372394,
//         "rms": 1.2291663811577225
//       },
//       "commonFixed": {
//         "within": 0.8587294468631499,
//         "between": 0.6519432058098953,
//         "rms": 1.2290942407614824
//       }
//     },
//     {
//       "cut": 400,
//       "dates": [
//         {
//           "date": "2022-04-30",
//           "n": 77,
//           "mean": -2.1357142857142857,
//           "variance": 0.5136920222634511
//         },
//         {
//           "date": "2022-05-01",
//           "n": 135,
//           "mean": -1.7670370370370372,
//           "variance": 0.5947467764060351
//         },
//         {
//           "date": "2022-05-02",
//           "n": 100,
//           "mean": -3.7249999999999988,
//           "variance": 0.6124750000000002
//         },
//         {
//           "date": "2022-05-03",
//           "n": 2,
//           "mean": -4.05,
//           "variance": 1.6899999999999995
//         }
//       ],
//       "n": 314,
//       "pooled": {
//         "within": 0.5874923583729315,
//         "between": 0.7567075077473968,
//         "rms": 1.1593963369445015
//       },
//       "commonObserved": {
//         "within": 0.580425001695835,
//         "between": 0.7459695372587991,
//         "rms": 1.1516920330342804
//       },
//       "commonFixed": {
//         "within": 0.5759802302038965,
//         "between": 0.7373180063173193,
//         "rms": 1.1459922497648996
//       }
//     }
//   ]
// }
