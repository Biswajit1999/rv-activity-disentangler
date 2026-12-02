import {test} from "vitest";
import assert from "node:assert/strict";
import {audit} from "../scripts/neid-short-lag.mjs";
const fixture={
  "selection": {
    "accepted": 4
  },
  "source": {
    "querySha256": "fixture"
  },
  "records": [
    {
      "analysisPass": true,
      "archiveFlag": 0,
      "filename": "f0",
      "timestampUtc": "2022-01-01 12:00:00",
      "bjd": 2450000,
      "rvMetersPerSecond": 0,
      "snr": 100,
      "uncertaintyMetersPerSecond": 1
    },
    {
      "analysisPass": true,
      "archiveFlag": 0,
      "filename": "f1",
      "timestampUtc": "2022-01-01 12:00:00",
      "bjd": 2450000.0010416666,
      "rvMetersPerSecond": 2,
      "snr": 100,
      "uncertaintyMetersPerSecond": 1
    },
    {
      "analysisPass": true,
      "archiveFlag": 0,
      "filename": "f2",
      "timestampUtc": "2022-01-01 12:00:00",
      "bjd": 2450000.002083333,
      "rvMetersPerSecond": 4,
      "snr": 500,
      "uncertaintyMetersPerSecond": 1
    },
    {
      "analysisPass": true,
      "archiveFlag": 0,
      "filename": "f3",
      "timestampUtc": "2022-01-01 12:00:00",
      "bjd": 2450000.003125,
      "rvMetersPerSecond": 6,
      "snr": 500,
      "uncertaintyMetersPerSecond": 1
    }
  ]
};
test("fixed pairs survive nested SNR cuts without re-pairing",()=>{const d=audit(fixture).dates[0];assert.deepEqual(d.cuts.map(c=>c.n_pairs),[2,2,1,1]);assert.ok(Math.abs(d.cuts[0].median_abs_delta_over_sqrt2_mps-Math.SQRT2)<1e-12);});
test("common RV zero point cancels",()=>{const d=audit(fixture);const shifted=audit({...fixture,records:fixture.records.map(r=>({...r,rvMetersPerSecond:r.rvMetersPerSecond+100}))});assert.deepEqual(d,shifted);});
test("duplicate exposure identifiers rejected",()=>{assert.throws(()=>audit({...fixture,records:fixture.records.map(r=>({...r,filename:"duplicate"}))}));});
