# NEID post-restart chromatic stability: expanded stellar test

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; observational inference remains subject to scientific review.

## Result: the comparison depends on the wavelength coverage

| Target, selection | Accepted date pairs | Blue / red orders | Run 1 minus Run 2, blue minus red | 95% month-block diagnostic |
|---|---:|---:|---:|---:|
| HD 185144, own order set | 14 | 34 / 14 | +0.51 m/s | −0.51 to +1.16 m/s |
| HD 185144, orders also usable for HD 95735 | 14 | 14 / 14 | −0.02 m/s | −0.74 to +0.40 m/s |
| HD 95735, same orders as the preceding row | 26 | 14 / 14 | +0.26 m/s | −1.39 to +2.32 m/s |

All 84 selected spectra were obtained and hashed; metadata QC excluded two control pairs because the wavelength-calibration category differed from the nominal setting. All 26 M-dwarf pairs passed the target/mask/calibration and the 5 km/s barycentric-velocity difference gate. The table uses S/N ≥30 per order. The paired date selection started from UTC dates in the same calendar month and used the earliest exposure on each date. Every retained pair within a target uses the same order set.

The extra 20 blue orders available only in the control give **+0.88 m/s** against the same red anchor; the 14 shared blue orders give **−0.02 m/s**, with the dates, red orders and weights held fixed. This is a wavelength-coverage effect in the comparison, not evidence that faint blue data cause a physical calibration jump. Six control pairs not using any pilot exposure gave **−0.20 m/s** with the expanded control order set. Same-run neighboring-date comparisons also produced nonzero apparent changes: **+0.61 and +0.78 m/s** on the broad control mask, and **+0.37 and +1.76 m/s** for the M dwarf. These are mean placebo contrasts, not a null distribution. At S/N ≥50 there are only two blue orders in the M-dwarf complete-case intersection, below the five-order screening minimum; that result is not estimable with this protocol.

This is an empirical warning about comparability, **not a detection** and not equivalence to zero. The bootstrap resamples calendar-month clusters, not full independent observing seasons; its intervals are descriptive. The M dwarf retains chromatic activity and mask-specific effects. The differential statistic cancels a common Doppler term to first order and cannot establish the absolute red-channel zero point or remove a chromatic stellar signal. This is not the ensemble estimate in [Gupta et al., §III.3](https://arxiv.org/html/2506.23704v2#S3.SS3) or the solar v1.3 result; different coverage, samples and pipeline versions matter.

## Independent follow-up screened

The public metadata screen found **63 pre-upgrade and 87 post-upgrade HD 185144 dates** in DRP v1.5.2. HD 10700 had 44 and 49 dates on that same version. These are exact-name metadata counts before science quality cuts, not usable nights. The [NEID era history](https://neid.ipac.caltech.edu/docs/NEID-DRP/rveras.html) gives a separate intervention: the 2024 comb upgrade changed the wavelength coverage. Test orders that newly gained comb calibration against bands that did not switch, validate physical orders from SCIWAVE, and account for the [etalon maintenance interval](https://neid.ipac.caltech.edu/docs/NEID-DRP/calibrations.html). The 2024 wavelength-dependent test is not run by this commit.

## Reproduce

The [analysis plan](analysis_plan.md), frozen [candidate metadata](candidate_archive.csv), [paired manifest](extended_manifest.csv), [results and file hashes](extended_results.json) and [2024 screen](coverage_2024.json) are included. Source: [NExScI NEID archive](https://neid.ipac.caltech.edu/search.php); Astropy 8.0.3, NumPy 2.5.5, nexsci-rv 1.0.2.

```sh
python select_extended.py candidate_archive.csv | cmp - extended_manifest.csv
python download_extended.py extended_manifest.csv /tmp/neid_extended_fits --accept-large-download
python analyze_extended.py extended_manifest.csv /tmp/neid_extended_fits ../neid-stellar-control/paired_manifest.csv /tmp/neid_extended_result.json
python test_extended.py
python screen_2024.py > /tmp/neid_2024_coverage.json
```

Run from this directory. The full FITS transfer is about 9 GB; use a cloud environment or suitable broadband. FITS files are not in Git. The coverage query is a live archive check and can change as observations are reprocessed.
