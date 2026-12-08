# Tau Ceti: does the 2024 NEID wavelength fingerprint repeat?

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; scientific interpretation subject to review.

## Result

Using the **same 26 physical orders** and G8 ESPRESSO mask as the HD 185144 benchmark, Tau Ceti (HD 10700) shows a **−7.37 m/s** mean contrast across the 2024 upgrade, in eight autumn 2023/2024 date pairs. All eight are negative; leaving out October or November gives −7.89 and −6.84 m/s, respectively. The independent-pair bootstrap interval (−8.86 to −5.90 m/s) is a diagnostic, not a season-level significance claim. S/N floors of 30 and 50 selected identical orders and pairs.

The **relative sizes of the offsets across the seven switch-candidate orders** agree between Tau Ceti and HD 185144 (descriptive Pearson r = 0.963; leave-one-order range 0.947–0.979). Order 127 had the largest negative offset on each star (−15.52 and −14.99 m/s). The seven orders share exposures and calibration: do not interpret this as seven independent detections or attach a Pearson p-value.

![Fixed-order velocity contrasts on both stars](fingerprint.svg)

| Contrast, earlier minus later | Pairs | Switch band minus both controls |
|---|---:|---:|
| HD 185144, spring 2024 vs spring 2025 (reference) | 11 | −5.24 m/s |
| Tau Ceti, autumn 2023 vs autumn 2024 (during etalon maintenance) | 8 | −7.37 m/s |
| Tau Ceti, autumn 2023 vs autumn 2025, nominal calibration only | 4 | −7.41 m/s, descriptive only |
| Tau Ceti, autumn 2023 vs autumn 2025, including one modified-calibration pair | 5 | −7.87 m/s, exploratory |

The two Tau Ceti comparisons share one 2023 exposure and are not independent. The 2024 FITS history names a new LFC modes master and the same ThAr and etalon reference files as 2023. That does **not** imply the etalon was in use: the [NEID calibration history](https://neid.ipac.caltech.edu/docs/NEID-DRP/calibrations.html) says it was removed in July 2024, before these spectra, and daily drift was derived from comb data during maintenance. The 2025 Tau Ceti files show the newer etalon reference. The cross-star agreement and timing support an instrument or reduction origin and disfavor **etalon reinstallation alone**, but do not separate the 2024 upgrade from the simultaneous switch in the drift reference or prove the actual calibration source of each order. The [NEID era history](https://neid.ipac.caltech.edu/docs/NEID-DRP/rveras.html) already documents a broadband change; this work checks the order-level pattern, not a new overall effect or a planet.

## Selection and repeatability

The original 2024/2025 matched-spring screen found no second star meeting eight date pairs across two months. The follow-up autumn 2023/2025 metadata screen also found none; Tau Ceti had five pairs before header QC. Those were retained as exploratory, with the modified-header case reported separately. A metadata-only 2023/2024 comparison yielded eight Tau Ceti pairs in October and November. No velocity values selected a target, pair or order. The autumn 2024 comparison uses different seasons and intervention context from the original spring check.

The same science mode, DRP version (v1.5.2), nominal wavelength algorithm and barycentric match (≤5 km/s at order 100) checks apply. Plot values are per-order differences relative to the mean of the two fixed comparison bands. See fingerprint.json for estimates, exact order lists and file overlap. The FITS header metadata and hashes are in each result JSON. The cap of four date pairs per month and five-day maximum day-of-month gap carried over. The G8 mask was selected by paired header count for Tau Ceti, without velocity data.

Run from this directory with NumPy, Astropy, and nexsci-rv. The FITS transfers total roughly 2.8 GB.

```sh
python select_replication.py --window spring
python select_replication.py --window autumn
# Optional: python select_maintenance.py (refreshes the archived metadata)
base=../neid-comb-upgrade-2024
for sample in autumn_exploratory maintenance; do
  python ../neid-stellar-extended/download_extended.py "${sample}_manifest.csv" /tmp/tauceti_fits --accept-large-download
  python replicate_upgrade.py "${sample}_manifest.csv" /tmp/tauceti_fits "$base/audit.json" "$base/order_rvs.csv" "${sample}_result.json" "${sample}_orders.csv"
done
python summarize_replication.py maintenance_result.json autumn_exploratory_result.json fingerprint.json fingerprint.svg
python test_replication.py
```

Observations: [NExScI NEID archive](https://neid.ipac.caltech.edu/search.php). The next discriminating test is to reconstruct the base wavelength solution separately from the within-night drift using calibration products near the change.
