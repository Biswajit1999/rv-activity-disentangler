// Fixed-support audit of public NEID SCIWAVE centers and CCF velocities.
const C = 299792458;
const groups = {
  blue_control: [138, 139, 140, 141, 142, 143, 144],
  switch_candidate: [125, 126, 127, 128, 129, 130, 131],
  red_control: [99, 100, 101, 102, 104, 105, 106, 107, 108, 109, 110, 111],
};
const label = new Map(Object.entries(groups).flatMap(([b, ids]) => ids.map(o => [o, b])));
const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
const average = (orders, field, ids) => mean(ids.map(o => orders.get(o)[field]));
const centersMs = (a, b) => C * Math.log1p((a - b) / b);
const parse = (csv) => {
  const [head, ...rows] = csv.trim().split(/\r?\n/);
  if (head !== "file,pair,era,order,band,nm,rv_m_s,snr") throw Error("Unexpected CSV fields");
  const pairs = new Map();
  for (const row of rows) {
    const [filename, id, era, order, band, nm, rv, snr] = row.split(",");
    const o = Number(order);
    if (!id || !filename || !["pre", "post"].includes(era) || label.get(o) !== band ||
        ![nm, rv, snr].every(x => x && Number.isFinite(Number(x))) ||
        !(Number(nm) > 0 && Number(snr) >= 30)) throw Error("Unexpected order row: " + row);
    if (!pairs.has(id)) pairs.set(id, {});
    const pair = pairs.get(id);
    pair[era] ??= {filename, orders: new Map()};
    if (pair[era].filename !== filename || pair[era].orders.has(o)) throw Error("Duplicate or mixed exposure: " + row);
    pair[era].orders.set(o, {nm: Number(nm), rv: Number(rv)});
  }
  for (const [id, pair] of pairs) {
    for (const era of ["pre", "post"]) if (pair[era]?.orders.size !== label.size) {
      throw Error("Incomplete fixed support: " + id + "/" + era);
    }
  }
  if (!pairs.size) throw Error("No pairs");
  return pairs;
};

function correlation(a,b) {
  const x = mean(a), y = mean(b);
  return a.reduce((s,v,i) => s + (v-x)*(b[i]-y), 0) /
    Math.sqrt(a.reduce((s,v) => s+(v-x)**2,0) * b.reduce((s,v) => s+(v-y)**2,0));
}

export function audit(csv) {
  const pairs = parse(csv);
  const byOrder = new Map([...label].map(([o]) => [o, []]));
  const byPair = [];
  const eraRelativeToFirst = {pre:[], post:[]};
  const first = pairs.values().next().value.pre.orders;
  for (const [id, {pre,post}] of pairs) {
    for (const [e, obs] of Object.entries({pre,post})) {
      const dx = ids => mean(ids.map(o => centersMs(obs.orders.get(o).nm,first.get(o).nm)));
      eraRelativeToFirst[e].push(dx(groups.switch_candidate)-dx(groups.blue_control));
    }
    const delta = new Map([...label].map(([o]) => {
      const a = pre.orders.get(o), b = post.orders.get(o);
      return [o, {wave:centersMs(a.nm,b.nm), rv:a.rv-b.rv}];
    }));
    const result = {pair:id, pre:pre.filename, post:post.filename};
    for (const f of ["wave","rv"]) {
      const blues = average(delta,f,groups.blue_control);
      const reds = average(delta,f,groups.red_control);
      const ref = (blues+reds)/2;
      const sw = average(delta,f,groups.switch_candidate);
      result[f] = {both:sw-ref, blue:sw-blues, red:sw-reds};
      for (const [o,d] of delta) {
        const all = byOrder.get(o);
        if (f==="wave") all.push({wave:d[f]-ref});
        else all.at(-1).rv = d[f]-ref;
      }
    }
    result.residual = result.rv.both-result.wave.both;
    byPair.push(result);
  }
  const orderMeans = [...byOrder].map(([order,rows]) => ({order,band:label.get(order),
    wave:mean(rows.map(x=>x.wave)),rv:mean(rows.map(x=>x.rv))})).sort((a,b)=>a.order-b.order);
  const sw = orderMeans.filter(o => o.band === "switch_candidate");
  const summarize = (rows) => Object.fromEntries(["wave","rv"].map(f =>
    [f,Object.fromEntries(["both","blue","red"].map(ref => [ref,mean(rows.map(p=>p[f][ref]))]))]));
  const months = [...new Set(byPair.map(p => p.pair.split("-")[0]))];
  return {
    nPairs:byPair.length, nOrders:label.size, nWaveNegative:byPair.filter(p=>p.wave.both<0).length,
    means_ms:summarize(byPair), residual_mean_ms:mean(byPair.map(p=>p.residual)),
    leave_month_out_ms:Object.fromEntries(months.filter(() => months.length>1)
      .map(m=>[m,summarize(byPair.filter(p=>p.pair.split("-")[0]!==m))])),
    switch_minus_blue_relative_to_first_pre_ms:eraRelativeToFirst,
    switch_minus_blue_range_ms:Object.fromEntries(Object.entries(eraRelativeToFirst)
      .map(([e,a])=>[e,Math.max(...a)-Math.min(...a)])),
    switch_order_shape_r:correlation(sw.map(o=>o.wave),sw.map(o=>o.rv)),
    byPair, orderMeans,
  };
}

// Run as: node audit.mjs [--test] (paths are relative to this file).
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {pathToFileURL} from "node:url";
const sources = {
  tau_ceti: "../neid-comb-replication/maintenance_orders.csv",
  hd_185144: "../neid-comb-upgrade-2024/order_rvs.csv",
};
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const csvs = Object.fromEntries(Object.entries(sources).map(([k,p]) =>
    [k,readFileSync(new URL(p,import.meta.url),"utf8")]));
  const data = Object.fromEntries(Object.entries(csvs).map(([k,csv]) => [k,audit(csv)]));
  if (process.argv.includes("--test")) {
    assert.equal(data.tau_ceti.nPairs,8);
    assert.equal(data.hd_185144.nPairs,11);
    for (const [k,csv] of Object.entries(csvs)) {
      const a = data[k];
      const [h,...rows] = csv.trim().split(/\r?\n/);
      const rescaled = [h,...rows.map(r => {
        const x = r.split(",");
        x[5] = Number(x[5])*(x[2]==="pre" ? 1.0002 : 0.9999);
        return x.join(",");
      })].join("\n");
      const re = audit(rescaled);
      for (let i=0; i<a.nPairs; i++) for (const ref of ["both","blue","red"]) {
        assert.ok(Math.abs(re.byPair[i].wave[ref]-a.byPair[i].wave[ref]) < 1e-6);
      }
      assert.throws(() => audit([h,...rows.slice(1)].join("\n")),/Incomplete fixed support/);
      assert.throws(() => audit([h,...rows,rows[0]].join("\n")),/Duplicate/);
      assert.equal(a.nOrders,26);
      assert.equal(a.nWaveNegative,a.nPairs);
    }
    assert.ok(Math.abs(data.tau_ceti.means_ms.rv.both + 7.3652441407) < 1e-6);
    assert.ok(Math.abs(data.hd_185144.means_ms.rv.both + 5.24286674139) < 1e-6);
    assert.ok(Math.abs(data.tau_ceti.means_ms.wave.both + 5.45967935643) < 1e-6);
    assert.ok(Math.abs(data.hd_185144.means_ms.wave.both + 5.66168190253) < 1e-6);
    console.log("Fixed support, common-scale invariance, and both benchmarks passed.");
  } else console.log(JSON.stringify(data,null,2));
}
