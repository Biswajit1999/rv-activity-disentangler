# Control-band weighting sensitivity (2026-12-08)

AI-assisted, draft interpretation. Fixed retained NEID L2 pair summaries; no new FITS extraction. Parent f68fdba9a3c77cfc4a52a7971fa6368745d3efce. Inputs: maintenance_result.json blob 64317758ddee3f945d467bf52dfc08c41b44d266; autumn_exploratory_result.json blob e93187dab5fa3a1fdd42f789765c93a4c035879d. They retain FITS filenames, SHA-256, selection and calibration metadata.

## Question and fixed method

Does the chromatic switch-band contrast retain its sign for all convex combinations of the pre-existing blue/red comparison bands? Keep the existing 26 orders, S/N >= 30, date pairs, nominal QC, and BERV match; separately retain the modified-header exploratory panel. Define w in [0,1] as blue-control weight, contrast w*(switch-blue)+(1-w)*(switch-red), evaluate w=0,.25,.5,.75,1. Both endpoints negative for every pair is the descriptive robustness criterion; no p-values, no search for best weights. No new target selection. Existing 2025 nominal sample is below support threshold.

## Results

```json
{
  "reference": {
    "status": "exploratory",
    "n": 11,
    "weights": [
      {
        "blue_weight": 0,
        "mean_m_s": -4.277925880408486,
        "negative_pairs": 10
      },
      {
        "blue_weight": 0.25,
        "mean_m_s": -4.760396310899589,
        "negative_pairs": 11
      },
      {
        "blue_weight": 0.5,
        "mean_m_s": -5.24286674139069,
        "negative_pairs": 11
      },
      {
        "blue_weight": 0.75,
        "mean_m_s": -5.725337171881791,
        "negative_pairs": 11
      },
      {
        "blue_weight": 1,
        "mean_m_s": -6.207807602372893,
        "negative_pairs": 11
      }
    ],
    "all_pairs_negative_for_any_convex_weight": false,
    "mean_control_difference_m_s": 1.9298817219644058
  },
  "maintenance": {
    "status": "exploratory",
    "n": 8,
    "weights": [
      {
        "blue_weight": 0,
        "mean_m_s": -6.887453094910182,
        "negative_pairs": 8
      },
      {
        "blue_weight": 0.25,
        "mean_m_s": -7.126348617804617,
        "negative_pairs": 8
      },
      {
        "blue_weight": 0.5,
        "mean_m_s": -7.365244140699054,
        "negative_pairs": 8
      },
      {
        "blue_weight": 0.75,
        "mean_m_s": -7.604139663593492,
        "negative_pairs": 8
      },
      {
        "blue_weight": 1,
        "mean_m_s": -7.8430351864879295,
        "negative_pairs": 8
      }
    ],
    "all_pairs_negative_for_any_convex_weight": true,
    "mean_control_difference_m_s": 0.9555820915777478
  },
  "nominal_2025": {
    "status": "insufficient_support",
    "n": 4,
    "weights": [
      {
        "blue_weight": 0,
        "mean_m_s": -7.83148426296318,
        "negative_pairs": 4
      },
      {
        "blue_weight": 0.25,
        "mean_m_s": -7.621877322084116,
        "negative_pairs": 4
      },
      {
        "blue_weight": 0.5,
        "mean_m_s": -7.412270381205054,
        "negative_pairs": 4
      },
      {
        "blue_weight": 0.75,
        "mean_m_s": -7.202663440325992,
        "negative_pairs": 4
      },
      {
        "blue_weight": 1,
        "mean_m_s": -6.9930564994469275,
        "negative_pairs": 4
      }
    ],
    "all_pairs_negative_for_any_convex_weight": true,
    "mean_control_difference_m_s": -0.8384277635162518
  },
  "modified_2025": {
    "status": "exploratory",
    "n": 5,
    "weights": [
      {
        "blue_weight": 0,
        "mean_m_s": -8.353664883715611,
        "negative_pairs": 5
      },
      {
        "blue_weight": 0.25,
        "mean_m_s": -8.109549710697364,
        "negative_pairs": 5
      },
      {
        "blue_weight": 0.5,
        "mean_m_s": -7.865434537679119,
        "negative_pairs": 5
      },
      {
        "blue_weight": 0.75,
        "mean_m_s": -7.621319364660873,
        "negative_pairs": 5
      },
      {
        "blue_weight": 1,
        "mean_m_s": -7.377204191642624,
        "negative_pairs": 5
      }
    ],
    "all_pairs_negative_for_any_convex_weight": true,
    "mean_control_difference_m_s": -0.9764606920729854
  }
}
```

The seven synthetic assertions and numerical functions ran in a JS isolate against exact fetched input text. Node CLI/checksum guard and new CI not yet executed. Run `node research/neid-comb-replication/control_weight_audit.mjs`.

## Literature screening and interpretation

Search 2026-12-08: NEID radial velocity era 2024 laser frequency comb upgrade etalon maintenance calibration order wavelength; NEID chromatic radial velocity order dependent instrumental calibration. Official NEID DRP era history (https://neid.ipac.caltech.edu/docs/NEID-DRP/rveras.html) documents a calibration-era change and expanded comb coverage; calibration history (https://neid.ipac.caltech.edu/docs/NEID-DRP/calibrations.html) documents removal of the etalon in 2024 and subsequent reinstall. Pipeline algorithms https://neid.ipac.caltech.edu/docs/NEID-DRP/algorithms.html describe the calibration sources. Instrumental chromatic offsets are not a novel phenomenon. This is a bounded check of dependence on the chosen control weights, not independent replication, a new calibration or a claim about the cause. Both stars share instrument and reduction; 2024 and 2025 Tau Ceti panels share one exposure. The original reference and maintenance samples are small. Next test: independently measure wavelength-solution and drift-reference changes using calibration products.
