import { test } from "vitest";
import assert from "node:assert/strict";
import { audit, describe } from "../scripts/neid-night-influence.mjs";

test("robust location and scatter are independent of sample order", () => {
  const a=describe([1,2,3,100]);
  assert.equal(a.median_mps,2.5);
  assert.equal(a.scaled_mad_mps,1.4826);
  assert.deepEqual(a,describe([100,3,2,1]));
});

test("variance partition and leave-one-date-out agree with an analytic case", () => {
  const make=(day,rv,bjd)=>({timestampUtc:day+" 12:00:00",bjd,rvRelativeMetersPerSecond:rv,analysisPass:true});
  const report=audit({records:[make("2022-01-01",0,1),make("2022-01-01",2,1.1),make("2022-01-02",4,2),make("2022-01-02",6,2.1),{analysisPass:false}]});
  assert.equal(report.accepted,4);
  assert.equal(report.within_variance_mps2,1);
  assert.equal(report.between_variance_mps2,4);
  assert.ok(Math.abs(report.full.rms_mps**2-5)<1e-12);
  assert.ok(report.nights.every(n=>n.omit_date.n===2&&n.omit_date.rms_mps===1));
});

test("empty, nonfinite, and single-night samples fail explicitly", () => {
  assert.throws(()=>describe([]));
  assert.throws(()=>describe([Infinity]));
  assert.throws(()=>audit({records:[]}));
  assert.throws(()=>audit({records:[{analysisPass:true,bjd:1,rvRelativeMetersPerSecond:0,timestampUtc:"2022-01-01 12:00:00"}]}));
});
