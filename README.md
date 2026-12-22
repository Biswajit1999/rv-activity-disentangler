# NEID Solar RV Variability and Quality-Cut Audit

![NEID solar RV audit cover](public/social-preview.svg)

A reproducible observational audit of **2,000 public NEID Level-2 solar exposures**. The public interface now leads with the real archive result—not the repository's older synthetic planet/activity sliders.

**[Open the live study](https://biswajit1999.github.io/rv-activity-disentangler/)**

## Research question

How stable is the measured solar radial-velocity scatter when the same four-night archive sample is viewed night by night, across time lag, and under four declared signal-to-noise thresholds?

## Result

The fixed NExScI TAP query spans BJD 2459700–2459713 and returns 2,000 rows. The existing acceptance contract retains 635 exposures on four observed nights.

| Diagnostic | Result |
|---|---:|
| Accepted-window RV RMS, S/N ≥ 10 | 6.96 m/s |
| Strict-cut RV RMS, S/N ≥ 400 | 1.16 m/s |
| Retained exposures across that change | 635 → 314 |
| Nightly RMS range | 0.75–12.91 m/s |
| Nightly reduced χ² range | 13.36–180.35 |

The aggregate RMS changes by a factor of six across the precomputed thresholds. The fourth observed night dominates the loose-cut result. Pairwise velocity differences also increase from sub-hour to multi-day separation, but the sample is too short and discontinuous to identify the solar rotation period.

![Nightly weighted NEID radial velocities and pairwise velocity differences versus time separation](research/neid-variability.png)

[Download the evidence from the study page](https://biswajit1999.github.io/rv-activity-disentangler/#downloads), including all three diagnostic tables and the input ledger. The timeline reports how many visible points hit the display limit and can show the full range of the displayed rows.

This supports a quality-selection sensitivity result. It does **not** establish an activity correction, a planet recovery, or a causal explanation for the fourth night.

## Date-level sensitivity audit

The [UTC-date influence analysis](docs/NEID_NIGHT_INFLUENCE.md) shows that omitting 2022-05-03 reduces unweighted RMS from 6.96 to 1.24 m/s, without establishing its cause. [Full numerical ledger](research/neid-night-influence.json).

## Evidence path

1. `scripts/build_neid_solar.py` submits a fixed ADQL query to the official NExScI service.
2. `public/data/neid-solar-2459700-2459713.json` preserves all 2,000 rows, including archive flags, filenames, MD5 values and pipeline versions.
3. `scripts/analyze_neid_variability.py` calculates nightly weighted statistics, an irregular-cadence structure function, and four fixed S/N sensitivity points.
4. `research/neid-variability-summary.json` is the machine-readable result rendered by the website.
5. The test suite binds the interface to the 635-exposure count, four-night coverage and RMS sensitivity anchors.

## Reproduce

```bash
python -m pip install -r requirements-analysis.txt
python scripts/analyze_neid_variability.py
npm ci
npm run check
python -m pytest -q tests/test_neid_variability.py
```

Run the site locally with `npm run dev`, or build the GitHub Pages artifact with `npm run build`.

## Data contract

The browser bundle retains UTC, BJD, relative RV, formal RV uncertainty, extracted S/N, solar altitude, archive quality flag, FITS filename, archive MD5 and pipeline version. The local pass rule remains visible in both the interface and source data; excluded exposures are inspectable.

NEID's official archive documentation states that Level-2 products contain derived radial velocities and that flagged files did not pass archive quality control. The archive also recommends inspection of the full Level-2 products for precision work. This repository analyses compact metadata, not the complete spectral or activity-indicator HDUs.

## Scientific boundary

- The 13-day query contains accepted measurements on only four nights.
- Formal Level-2 uncertainties do not represent all shared systematics or stellar variability.
- The structure function contains many dependent pairs and is descriptive, not a periodogram or likelihood.
- S/N and solar-altitude correlations are diagnostics, not causal effects.
- No Ca II, Hα, CCF-shape, pyrheliometer, magnetogram or photometric activity series is modelled here.

The earlier deterministic injection functions remain tested in `src/science.ts` as a regression fixture, but they are no longer presented as the primary scientific result.

## Sources

- [NExScI NEID Solar RV Archive](https://neid.ipac.caltech.edu/help_solar.php)
- [NEID Level-2 data format](https://neid.ipac.caltech.edu/docs/NEID-DRP/dataformat.html)
- [NEID pipeline overview](https://neid.ipac.caltech.edu/docs/NEID-DRP/overview.html)
- [Temporal validation note](docs/NEID_TEMPORAL_VALIDATION.md)
- [Methods](docs/METHODS.md)

## Author and license

Biswajit Jana, 2026. Original code and documentation are released under the MIT License. Archive products retain their source terms and required acknowledgement.

## Solar restart calibration benchmark

The [order-level restart audit](research/neid-solar-restart/) compares published fitted solar RV offsets in blue and reliable laser-comb orders across the 2022 interruption. It checks sign and order selection without treating the corrected RV series as independent measurements.

The [paired stellar control](research/neid-stellar-control/) tests a small matched set of HD 185144 spectra separately, with the per-order S/N sensitivity reported explicitly.

The [expanded two-star test](research/neid-stellar-extended/) holds dates and weights fixed while comparing wavelength coverage. The apparent control-star shift shrinks to near zero when restricted to orders both stars can use.

The [2024 laser-comb follow-up](research/neid-comb-upgrade-2024/) compares the newly covered band with two comparison bands on season-matched HD 185144 spectra, recording the simultaneous change in the etalon master.

The [Tau Ceti replication](research/neid-comb-replication/) tests the same order fingerprint on a second star, including observations during the 2024 etalon maintenance window.

## Literature comparison: selection and time averaging (2026-12-17)

*Observing the Sun as a Star: Design and Early Results from the NEID Solar Feed* (2022), [AJ DOI 10.3847/1538-3881/ac5622](https://doi.org/10.3847/1538-3881/ac5622), demonstrates that weather selection and time averaging change measured scatter. Its selected commissioning-day daily-bin RMS is not directly comparable with this repository's exposure-level four-night RMS. The [2021–2024 high-level NEID solar products](https://zenodo.org/records/13363762) provide binned RVs, activity indicators and differential-extinction estimates for a separate follow-up. Match BJD conventions and exposure identities; compare on identical exposure/night support before attributing the anomalous night to astrophysics or instrument state. A leave-one-night-out diagnostic is influence analysis, not an activity-removal validation.

Source records screened 2026-12-17; AI-assisted annotation; no new numerical result.


### Matched-cadence RV averaging

[Executed diagnostic](research/neid-cadence-averaging.json) uses nonoverlapping contiguous eight-exposure parent blocks, then averages 1, 2, 4 and 8 exposures on identical timestamps. It isolates within-date scatter and includes block-bootstrap intervals and S/N/gap sensitivity, without asserting a causal p-mode or instrument correction. Reproduce with `node scripts/neid_cadence_averaging.cjs`.
