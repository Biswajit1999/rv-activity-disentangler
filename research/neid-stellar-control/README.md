# NEID stellar control: paired chromatic restart test

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; interpretation subject to scientific review.

## Result

A calendar-matched check on **18 public NEID spectra of HD 185144** gave a **+1.43 m/s** mean blue-minus-comb shift (Run 1 minus Run 2), using 8 accepted date pairs and 35 blue / 14 red orders shared by every pair. With stricter per-order S/N, the **same 8 pairs** gave **+1.04 m/s** when one blue order (156) dropped out. The nominal independent-pair bootstrap spans **+0.38 to +2.46 m/s** at S/N ≥30 and **−0.18 to +2.22 m/s** at ≥50. These are exploratory sensitivity intervals, not a detection claim: adjacent dates may be correlated and only two calendar months contribute. Removing any single date pair left the primary mean positive (range +1.18 to +1.79 m/s). Tightening the analysis to a maximum 5 km/s difference in the order-100 barycentric correction retained the same pairs as the wider diagnostic cuts. The nominal direction is consistent across cuts; the uncertainty is sensitive to order selection.

This is a **single-star control from a single pipeline version**, not the FGK population result in [Gupta et al., §III.3](https://arxiv.org/html/2506.23704v2#S3.SS3) and not a velocity measurement of the M dwarf HD 95735. It measures the differential response and cannot determine the absolute red-channel zero point. The related [published solar benchmark](../neid-solar-restart/) is not a comparison on equal terms: different reduction, targets, and observing setup.

## Method and reproduction

1. Select DRP v1.5.3 April/May HD 185144 records bracketing the archive's 2022 era change. Pair dates within each month, minimizing summed absolute day-of-month difference, then take the earliest listed exposure that day. No selection by velocity and no replacement after a failed cut. The 77 metadata rows used for pairing and the 18 selected FITS paths are included.
2. Require the same HR mode, G8 ESPRESSO mask, nominal LFCplusThAr and dailymodel0 calibration. Pair 05-01 was excluded because the 2022-05-09 exposure used LFCplusThArModified. Record BERV using the order-100 barycentric correction. Parse the barycentric order RVs from CCFS and confirm order-to-wavelength mapping from SCIWAVE. Use physical orders 123–157 and 98–112. Require nonzero order RVs, positive CCF weights and median flux/sqrt(variance) S/N of at least 30 in the central 3000 pixels (sensitivity: 50).
3. Freeze the intersection of eligible orders across both exposures and all accepted pairs at each threshold. Average equal-weight order differences within each band, subtract red from blue for each pair and give pairs equal weight. This removes the shared achromatic term to first order, not wavelength-dependent stellar or instrument effects. The independent-pair bootstrap preserves the paired contrast but not temporal correlation.

From this directory (tested with astropy 8.0.3, NumPy 2.5.5, nexsci-rv 1.0.2):

```sh
python select_pairs.py control_v153_archive.csv > /tmp/neid_paired_manifest.csv
python download_selected.py paired_manifest.csv /tmp/neid_fits --accept-large-download
python audit_stellar.py paired_manifest.csv /tmp/neid_fits /tmp/neid_control_full.json --summary /tmp/neid_control_summary.json
python test_audit_stellar.py
```

The FITS download is roughly 2 GB; the repository includes only metadata, file digests, code and the compact result. The next test is a longer baseline with season-block and within-era placebo checks, followed by the M dwarf on matched wavelength/S/N support. Data: [NExScI NEID archive](https://neid.ipac.caltech.edu/search.php); [RV eras](https://neid.ipac.caltech.edu/docs/NEID-DRP/rveras.html); [FITS format](https://neid.ipac.caltech.edu/docs/NEID-DRP/dataformat.html).
