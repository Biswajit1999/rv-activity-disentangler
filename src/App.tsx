import { useEffect, useMemo, useState } from "react";
import variability from "../research/neid-variability-summary.json";
import summaryFigure from "../research/neid-variability.png";
import nightlyCsv from "../research/neid-nightly-variability.csv?url";
import selectionCsv from "../research/neid-selection-sensitivity.csv?url";
import structureCsv from "../research/neid-structure-function.csv?url";
import "./styles.css";

type RecordRow={timestampUtc:string;bjd:number;rvRelativeMetersPerSecond:number;uncertaintyMetersPerSecond:number;snr:number;sunAltitudeDegrees:number;archiveFlag:number;analysisPass:boolean;filename:string;archiveMd5:string;pipelineVersion:string};
type Dataset={source:{tapUrl:string;query:string;querySha256:string;archiveHelp:string;credit:string};selection:{bjdStart:number;bjdStop:number;returned:number;accepted:number;archiveFlagged:number;rvCenterMetersPerSecond:number;rule:string};diagnostics:{acceptedRmsMetersPerSecond:number;rvSnrPearson:number;rvSunAltitudePearson:number};records:RecordRow[];warning:string};
type Night={bjd_day:number;count:number;weighted_mean_rv_mps:number;formal_mean_error_mps:number;observed_rms_mps:number;reduced_chi2:number};
type Lag={lag_low_days:number;lag_high_days:number;pair_count:number;median_abs_difference_over_sqrt2_mps:number;p16_mps:number;p84_mps:number};
type Cut={snr_minimum:number;count:number;rv_rms_mps:number;rv_snr_pearson:number;rv_altitude_pearson:number};

const DATA_URL=`${import.meta.env.BASE_URL}data/neid-solar-2459700-2459713.json`;
const nights=variability.analyses.nightly_weighted_variability as Night[];
const lags=variability.analyses.irregular_cadence_structure_function as Lag[];
const cuts=variability.analyses.quality_selection_sensitivity as Cut[];
const fmt=(value:number,digits=2)=>value.toLocaleString("en-GB",{maximumFractionDigits:digits,minimumFractionDigits:digits});

function Timeline({data,showRejected,fullRange}:{data:Dataset;showRejected:boolean;fullRange:boolean}){
  const width=1200,height=430,p=42;
  const visible=data.records.filter(row=>showRejected||row.analysisPass);
  const limit=fullRange?Math.max(35,Math.ceil(Math.max(...visible.map(row=>Math.abs(row.rvRelativeMetersPerSecond)))/10)*10):35;
  const clipped=visible.filter(row=>Math.abs(row.rvRelativeMetersPerSecond)>limit).length;
  const xs=(value:number)=>p+(value-data.selection.bjdStart)/(data.selection.bjdStop-data.selection.bjdStart)*(width-2*p);
  const capped=(value:number)=>Math.max(-limit,Math.min(limit,value));
  const ys=(value:number)=>height/2-capped(value)/limit*(height/2-p);
  const guide=fullRange?Math.round(limit/2):20;
  return <><svg className="rv-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`NEID solar relative radial velocity, displayed from minus ${limit} to plus ${limit} metres per second`}>
    <line className="axis" x1={p} x2={width-p} y1={height/2} y2={height/2}/>
    {[-guide,guide].map(value=><line className="guide" key={value} x1={p} x2={width-p} y1={ys(value)} y2={ys(value)}/>)}
    {visible.map((row,index)=><circle key={`${row.filename}-${index}`} className={row.analysisPass?"pass":"reject"} cx={xs(row.bjd)} cy={ys(row.rvRelativeMetersPerSecond)} r={row.analysisPass?2.25:1.55}><title>{row.timestampUtc} · {fmt(row.rvRelativeMetersPerSecond,2)} m/s · {row.analysisPass?"passes declared cut":"excluded"}</title></circle>)}
    <text x={p} y={20}>+{limit} m s⁻¹</text><text x={p} y={height-10}>−{limit} m s⁻¹</text><text x={width-p} y={height-10} textAnchor="end">BJD {data.selection.bjdStart}–{data.selection.bjdStop} →</text>
  </svg><p className="timeline-scale" aria-live="polite">{clipped ? `${clipped.toLocaleString()} of ${visible.length.toLocaleString()} displayed velocities are clipped to ±${limit} m/s. Enable the full range to locate them at their measured values.` : `All ${visible.length.toLocaleString()} displayed velocities fit inside ±${limit} m/s.`}</p></>;
}

function NightAudit(){
  const max=Math.max(...nights.map(row=>row.observed_rms_mps));
  return <article className="figure-card night-audit"><div className="figure-head"><div><span className="kicker">NIGHT-BY-NIGHT AUDIT</span><h3>One night dominates the window.</h3></div><p>Observed RMS; formal error on the weighted mean is shown below each bar.</p></div><div className="night-bars" role="img" aria-label="Observed radial velocity RMS for four NEID solar observing nights">
    {nights.map((row,index)=><div className="night-column" key={row.bjd_day}><div className="bar-space"><span className="bar-value">{fmt(row.observed_rms_mps,2)}</span><i style={{height:`${Math.max(4,row.observed_rms_mps/max*100)}%`}} className={index===3?"outlier":""}/></div><b>Night {index+1}</b><small>{row.count} exposures</small><small>mean σ = {fmt(row.formal_mean_error_mps,3)} m/s</small></div>)}
  </div><p className="figure-note">Night 4 reaches 12.91 m/s RMS and reduced χ² = 180.35. The other three nights span 0.75–1.24 m/s RMS. This is heterogeneity to diagnose, not evidence of a solar rotation period.</p></article>;
}

function StructureFunction(){
  const width=900,height=390,p={l:70,r:24,t:24,b:60};
  const points=lags.map(row=>({x:Math.sqrt(row.lag_low_days*row.lag_high_days),y:row.median_abs_difference_over_sqrt2_mps,lo:row.p16_mps,hi:row.p84_mps,n:row.pair_count}));
  const x0=Math.log10(Math.min(...points.map(point=>point.x))),x1=Math.log10(Math.max(...points.map(point=>point.x))),y1=Math.max(...points.map(point=>point.hi))*1.05;
  const sx=(value:number)=>p.l+(Math.log10(value)-x0)/(x1-x0)*(width-p.l-p.r),sy=(value:number)=>height-p.b-value/y1*(height-p.t-p.b);
  const path=points.map((point,index)=>`${index?"L":"M"}${sx(point.x).toFixed(1)} ${sy(point.y).toFixed(1)}`).join(" ");
  return <article className="figure-card structure-card"><div className="figure-head"><div><span className="kicker">IRREGULAR-CADENCE STRUCTURE FUNCTION</span><h3>Velocity differences grow with separation.</h3></div><p>Median |ΔRV|/√2; whiskers span the 16th–84th percentiles.</p></div><svg className="science-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="NEID solar radial velocity structure function versus time lag">
    {[0,3,6,9].map(value=><g key={value}><line className="grid" x1={p.l} x2={width-p.r} y1={sy(value)} y2={sy(value)}/><text x={p.l-10} y={sy(value)+4} textAnchor="end">{value}</text></g>)}
    {[.001,.01,.1,1].map(value=><g key={value}><line className="grid vertical" x1={sx(value)} x2={sx(value)} y1={p.t} y2={height-p.b}/><text x={sx(value)} y={height-p.b+22} textAnchor="middle">{value}</text></g>)}
    {points.map(point=><g key={point.x}><line className="whisker" x1={sx(point.x)} x2={sx(point.x)} y1={sy(point.lo)} y2={sy(point.hi)}/><circle cx={sx(point.x)} cy={sy(point.y)} r="5"><title>{fmt(point.x,4)} d · {fmt(point.y,2)} m/s · {point.n.toLocaleString()} pairs</title></circle></g>)}
    <path className="trend" d={path}/><text className="axis-label" x={width/2} y={height-10} textAnchor="middle">pair separation [days, logarithmic]</text><text className="axis-label" x="17" y={height/2} textAnchor="middle" transform={`rotate(-90 17 ${height/2})`}>median |ΔRV| / √2 [m/s]</text>
  </svg><details><summary>Open numerical structure-function table</summary><div className="table-scroll"><table><thead><tr><th>Lag range (d)</th><th>Pairs</th><th>Median (m/s)</th><th>16–84% (m/s)</th></tr></thead><tbody>{lags.map(row=><tr key={row.lag_low_days}><td>{fmt(row.lag_low_days,4)}–{fmt(row.lag_high_days,4)}</td><td>{row.pair_count.toLocaleString()}</td><td>{fmt(row.median_abs_difference_over_sqrt2_mps,2)}</td><td>{fmt(row.p16_mps,2)}–{fmt(row.p84_mps,2)}</td></tr>)}</tbody></table></div></details></article>;
}

function CutAudit(){const max=Math.max(...cuts.map(row=>row.rv_rms_mps));return <article className="figure-card cut-audit"><div className="figure-head"><div><span className="kicker">SELECTION SENSITIVITY</span><h3>The answer depends on the quality cut.</h3></div><p>Four precomputed thresholds; no free-form slider and no hidden re-fit.</p></div><div className="cut-list">{cuts.map(row=><div className="cut-row" key={row.snr_minimum}><div><b>S/N ≥ {row.snr_minimum}</b><small>{row.count} exposures retained</small></div><div className="meter"><i style={{width:`${row.rv_rms_mps/max*100}%`}}/></div><strong>{fmt(row.rv_rms_mps,2)} m/s</strong></div>)}</div><p className="figure-note">RMS falls from 6.96 to 1.16 m/s as the minimum S/N rises from 10 to 400. This does not prove that low-S/N measurements are “bad”; it proves the headline scatter is selection-sensitive.</p></article>}

export default function App(){
  const[data,setData]=useState<Dataset|null>(null),[error,setError]=useState(""),[showRejected,setShowRejected]=useState(true),[theme,setTheme]=useState(()=>localStorage.getItem("neid-theme")||"light");
  const [fullRange, setFullRange] = useState(false);
  useEffect(()=>{document.documentElement.dataset.theme=theme;localStorage.setItem("neid-theme",theme)},[theme]);
  useEffect(()=>{fetch(DATA_URL).then(response=>{if(!response.ok)throw Error(`HTTP ${response.status}`);return response.json()}).then(setData).catch(reason=>setError(String(reason)))},[]);
  const days=useMemo(()=>data?[...new Set(data.records.filter(row=>row.analysisPass).map(row=>row.timestampUtc.slice(0,10)))]:[],[data]);
  if(error)return <main className="state"><strong>Archive data did not load.</strong><span>{error}</span></main>;
  if(!data)return <main className="state">Opening the NEID solar ledger…</main>;
  return <><a className="skip-link" href="#result">Skip to the result</a><header><a className="brand" href="#top"><span>☉</span> NEID solar audit</a><nav><a href="#result">Result</a><a href="#timescales">Timescales</a><a href="#provenance">Provenance</a></nav><button className="theme-toggle" type="button" onClick={()=>setTheme(theme==="dark"?"light":"dark")} aria-pressed={theme==="dark"}>{theme==="dark"?"Day":"Night"}</button></header><main id="top">
    <section className="hero"><div className="hero-copy"><p className="eyebrow">REAL NEID LEVEL-2 DATA · QUALITY-CONTROL CASE STUDY</p><h1>How quiet is the Sun<br/><em>after the cut?</em></h1><p className="lede">A 2,000-exposure archive query becomes 635 accepted measurements across four observed nights. The experiment asks a narrower—and more useful—question than “did we remove activity?”: <strong>which variability survives each declared data-quality decision?</strong></p><div className="hero-links"><a href="#result">Read the result</a><a href={data.source.archiveHelp} target="_blank" rel="noreferrer">Open NEID documentation ↗</a></div></div><aside className="hero-result"><span>PRIMARY RESULT</span><strong>6.96 → 1.16</strong><b>m/s RV RMS</b><p>when the precomputed S/N threshold changes from 10 to 400</p><small>635 → 314 retained exposures</small></aside></section>
    <section className="receipt" aria-label="Dataset receipt"><div><span>Archive rows</span><strong>{data.selection.returned.toLocaleString()}</strong></div><div><span>Analysis pass</span><strong>{data.selection.accepted}</strong></div><div><span>Observed nights</span><strong>{days.length}</strong></div><div><span>Pipeline versions</span><strong>{new Set(data.records.map(row=>row.pipelineVersion)).size}</strong></div></section>
    <section className="result" id="result"><div className="section-intro"><p className="kicker">01 / THE OBSERVATIONAL RESULT</p><h2>The full-window RMS is not a stable property of the Sun.</h2><p>It combines astrophysical variability, weather and illumination effects, formal measurement noise, pipeline behaviour, and a sharply uneven four-night sample. Changing a transparent quality rule changes the measured scatter by a factor of six.</p></div><div className="result-grid"><NightAudit/><CutAudit/></div><aside className="claim"><b>Supported</b><p>The accepted series is variable beyond its formal Level-2 errors, and its aggregate RMS is strongly sensitive to S/N selection.</p><b>Not supported</b><p>A solar rotation period, an activity correction, an Earth-analogue recovery, or a causal explanation for the anomalous fourth night.</p></aside></section>
    <section className="series" id="series"><div className="series-head"><div><p className="kicker">02 / INSPECT THE LEDGER</p><h2>Every plotted point has a file receipt.</h2></div><div className="timeline-options"><label><input type="checkbox" checked={showRejected} onChange={event=>setShowRejected(event.target.checked)}/> Show {data.selection.returned-data.selection.accepted} excluded rows</label><label><input type="checkbox" checked={fullRange} onChange={event=>setFullRange(event.target.checked)}/> Show full RV range</label></div></div><Timeline data={data} showRejected={showRejected} fullRange={fullRange}/><div className="legend"><span><i className="pass"/>passes declared contract</span><span><i className="reject"/>archive flag or local exclusion</span></div><details className="review"><summary>Inspect eight excluded records</summary><div className="table-scroll"><table><thead><tr><th>UTC</th><th>File</th><th>S/N</th><th>Reason</th></tr></thead><tbody>{data.records.filter(row=>!row.analysisPass).slice(0,8).map(row=><tr key={row.filename}><td>{row.timestampUtc.slice(0,19)}</td><td><code>{row.filename}</code></td><td>{fmt(row.snr,1)}</td><td>{row.archiveFlag?"archive flag":"local rule"}</td></tr>)}</tbody></table></div></details></section>
    <section className="timescales" id="timescales"><div className="section-intro"><p className="kicker">03 / WHAT CHANGES WITH TIME LAG?</p><h2>A rise is visible. A rotation period is not.</h2><p>Pairwise velocity differences increase from sub-hour to multi-day separation. But the 13-day query contains accepted exposures on only four nights, so day-scale structure is entangled with night-to-night offsets and the anomalous final night.</p></div><StructureFunction/></section>
    <section className="method" id="provenance"><div className="section-intro"><p className="kicker">04 / REPRODUCIBLE METHOD</p><h2>Archive → declared cut → three diagnostics.</h2></div><ol><li><span>01</span><div><b>Acquire</b><p>Fixed ADQL query against the official NExScI NEID solar Level-2 service.</p></div></li><li><span>02</span><div><b>Preserve</b><p>UTC, BJD, RV/error, S/N, solar altitude, archive flag, filename, MD5 and pipeline version for all 2,000 rows.</p></div></li><li><span>03</span><div><b>Select visibly</b><p><code>{data.selection.rule}</code></p></div></li><li><span>04</span><div><b>Stress-test</b><p>Nightly weighted variability, irregular-cadence structure function, and four fixed S/N thresholds.</p></div></li></ol><div className="source-grid"><a href={data.source.tapUrl} target="_blank" rel="noreferrer"><span>Official service</span><b>NExScI TAP ↗</b></a><a href="https://github.com/Biswajit1999/rv-activity-disentangler" target="_blank" rel="noreferrer"><span>Code + tests</span><b>GitHub ↗</b></a><div><span>Query SHA-256</span><code>{data.source.querySha256}</code></div></div></section>
    <section className="science-downloads" id="downloads" aria-labelledby="downloads-title">
      <h2 id="downloads-title">Download the NEID evidence</h2>
      <figure>
        <img src={summaryFigure} width={1980} height={810} loading="lazy" alt="Nightly weighted radial velocities and median pairwise velocity differences versus time separation" />
        <figcaption>The figure and tables are generated from the same fixed archive sample as the interactive ledger.</figcaption>
      </figure>
      <p><a href={nightlyCsv} download="neid-nightly-variability.csv">Nightly statistics</a> · <a href={structureCsv} download="neid-structure-function.csv">Structure function</a> · <a href={selectionCsv} download="neid-selection-sensitivity.csv">Quality cuts</a> · <a href={DATA_URL} download>Full input ledger</a></p>
    </section>
    <aside className="boundary"><strong>Research boundary</strong><p>{variability.limitations} Level-2 products can contain activity indicators, but this compact metadata analysis does not ingest them; it is a variability and selection audit, not a stellar-activity model.</p></aside>
  </main><footer><span>Biswajit Jana · 2026</span><span>{data.source.credit}</span></footer></>;
}
