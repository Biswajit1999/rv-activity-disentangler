# NEID 2024: the signal is visible in the wavelength solution

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; scientific interpretation subject to review.

## Result

The pattern found in stellar velocities also appears in the **archived science-fibre wavelength arrays**, before measuring a stellar radial velocity. Reusing the frozen samples and physical orders from the [Tau Ceti](../neid-comb-replication/) and [HD 185144](../neid-comb-upgrade-2024/) analyses gives:

| Sample | Matched date pairs | Wavelength-grid contrast | Stellar CCF contrast |
|---|---:|---:|---:|
| Tau Ceti, autumn 2023 minus autumn 2024 | 8 | **−5.46 m/s** | −7.37 m/s |
| HD 185144, spring 2024 minus spring 2025 | 11 | **−5.66 m/s** | −5.24 m/s |

Every pair has a negative wavelength-grid contrast; both stars remain negative when any month is omitted (ranges −6.64 to −4.28 m/s and −6.02 to −5.41 m/s). The wavelength-grid and stellar-RV contrasts are evaluated on the same observations; these are not independent detections. Across the seven candidate orders, their descriptive correlations are 0.93 and 0.94. Order 127 has the largest negative offset in both measurements for both stars. Do not attach independent-order p-values.

## What is separated

For every pair and order, compute `c × log(lambda_pre / lambda_post)` at the median of a fixed detector segment (columns 3000:6000 in the extracted SCIWAVE rows). Average orders within each band, then subtract the mean of the blue and red control-band means from the switched-band mean. Any per-exposure wavelength-independent multiplier adds the same constant to all log changes and cancels exactly in this contrast. The [NEID DRP description](https://neid.ipac.caltech.edu/docs/NEID-DRP/algorithms.html#within-session-drift-correction) identifies its applied within-session drift as such a multiplier, `1/(1+v/c)`. The wavelength-array signal therefore cannot be created by the direct application of that scalar correction, regardless of whether the pipeline measured it using the comb or the etalon.

As a separate diagnostic, relative to the blue ThAr control alone, the switched-band centers are constant to numerical precision across pre-upgrade nights, then vary across the post-upgrade nights (3.29 m/s range for HD 185144 and 6.06 m/s for Tau Ceti). This is consistent with the [documented change in source assignment](https://neid.ipac.caltech.edu/docs/NEID-DRP/algorithms.html#lfcplusthar): the seven candidate orders occupy zero-based rows 42–48, within the 40–57 expansion. These products do not independently confirm which individual laser lines were accepted.

## Limits and next validation

This is a measurement of the relative wavelength solution present in the archive, not a reconstruction of absolute instrument drift. It does not separate every component of the nightly base solution, including the fitted comb coefficients, the LFC-derived zero-point transfer to the ThAr reference, and wavelength-dependent residuals of the instrument. The differences between CCF and grid contrasts (−1.91 and +0.42 m/s, respectively) are **not** residual-drift estimates: stellar lines weight pixels differently from a segment median, and the CCF can also depend on line shape, mask, and barycentric sampling. Matching the pattern on two stars and in the stored calibration supports an instrumental interpretation; it does not establish a new planet, an unpublished hardware effect, or the fraction of the RV shift caused by the comb. To quantify that fraction, recalculate the stellar CCF on identical flux arrays with a line-weighted wavelength-solution swap and compare with extracted calibration line residuals.

## Reproduction

Public NEID L2 v1.5.2 SCIWAVE centers are already pinned in the two input CSVs, so the audit runs offline without downloading FITS again. The earlier studies provide the observation manifests, FITS hashes and original extraction procedure. No exposure was added and no order was selected based on its velocity. The audit fails if any of the 26 fixed orders is lost or duplicated.

```sh
node research/neid-drift-decomposition/audit.mjs --test
node research/neid-drift-decomposition/audit.mjs > wavelength-summary.json
```

The output includes each date pair, all 26 physical orders, the two control contrasts separately, and the month-exclusion checks. The test injects large common wavelength scalings and checks that each contrast is unchanged to within 0.000001 m/s of numerical error.
