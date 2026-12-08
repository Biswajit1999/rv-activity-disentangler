# HD 185144: did NEID's 2024 comb upgrade leave a chromatic signature?

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; scientific interpretation subject to review.

## Measured contrast

The band that nominally gained laser-frequency-comb calibration shifted **−5.24 m/s relative to the mean of the two comparison bands**, defining the step as spring 2024 minus spring 2025. All **11 matched date pairs (22 public spectra)** have the same sign. The mean remains negative (−5.72 to −4.44 m/s) on leaving each month out. The independent-pair bootstrap diagnostic is −6.32 to −4.22 m/s; it does not quantify systematic error or establish significance across independent seasons.

| Earlier-minus-later step, then difference between bands | Mean |
|---|---:|
| Switch candidate minus blue control | −6.21 m/s |
| Switch candidate minus red control | −4.28 m/s |
| Blue control minus red control | +1.93 m/s |
| Switch candidate minus the mean of the two controls | **−5.24 m/s** |

Nearby dates on the same side of the upgrade gave mean switch-minus-controls contrasts of −1.33 m/s in 2024 and −0.48 m/s in 2025 (five nonoverlapping comparisons each). They use the same fixed orders and are diagnostic, not exchangeable placebo data. Raising the order S/N floor from 30 to 50, relaxing the barycentric matching gate from 5 to 10 km/s, and allowing the modified wavelength solution made no difference here: they did not change the retained exposures or orders.

## What the result can establish

The [observing era documentation](https://neid.ipac.caltech.edu/docs/NEID-DRP/rveras.html) already reports a change in overall zero point after the comb upgrade. The new analysis quantifies a **wavelength-localized contrast on this standard star** with two separate comparison bands. It does not establish a new instrumental effect or attribute the full 5.24 m/s to the comb. Both the LFC modes master and the etalon peak master changed between the two seasons; the HR ThAr wavelength master name remained the same in all 22 files. The [calibration history](https://neid.ipac.caltech.edu/docs/NEID-DRP/calibrations.html) also documents changes to lamp use. The comparison spans a year, not the precise changeover. The [wavelength headers](https://neid.ipac.caltech.edu/docs/NEID-DRP/algorithms.html#header-information) establish the science-fibre algorithm, not which calibration source was used per order on every date. The switch band is therefore nominal, with guard intervals around the approximate cutoff wavelengths. The controls are comparison bands, not assumed invariant.

## Method and repeatability

- Select HD 185144 spectra from 15 March to 31 May in 2024 and 2025 on the same DRP v1.5.2. These date ranges intentionally avoid the Etalon removal and early reinstallation interval, and the June 2025 comb fibre replacement. They don't remove the effect of the new Etalon cavity.
- Match by month, no more than five days apart in day of month. Greedily take the closest date pairs first, up to four pairs per month, using the earliest listed exposure from each date. The frozen candidate and pair lists use no velocity data.
- Require matching HR science mode and G8 mask, nominal LFCplusThAr and daily drift model, and primary 5 km/s proximity of the order-100 barycentric correction. Use fixed complete-case order support and equal weights in all bands. Verify physical order centers from SCIWAVE, positive CCF order weights and order S/N from science flux and variance. Bands in nm: 425–446 (7 blue control orders), 468–492 (7 switch candidates), 550–620 (12 red control orders).
- Compute the earlier-minus-later RV of each order inside each pair, then difference the band means. The common achromatic stellar term cancels to first order. The [audit JSON](audit.json) includes checks, contrasts, master identities and input file hashes; [order RVs](order_rvs.csv) include the measured wavelength centers and S/N used for order classification. A follow-up should repeat this on an independent standard-star series or directly recover per-order source assignments from calibration products around the transition. A comparison spanning the etalon maintenance window must explicitly model that intervention.

Run from this directory using astropy, numpy, nexsci-rv and optionally matplotlib:

```sh
python select_upgrade.py candidates.csv | cmp - manifest.csv
python ../neid-stellar-extended/download_extended.py manifest.csv /tmp/neid_upgrade_fits --accept-large-download
python audit_upgrade.py manifest.csv /tmp/neid_upgrade_fits /tmp/neid_upgrade_audit.json --orders-csv /tmp/neid_order_rvs.csv
python test_upgrade.py
python render_upgrade.py /tmp/neid_upgrade_audit.json /tmp/neid_upgrade_contrast.png
```

The FITS download is approximately 2.4 GB; the repository contains only metadata, compact analysis outputs and code.
