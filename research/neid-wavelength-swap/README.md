# NEID wavelength-grid swap on identical stellar spectra

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; scientific interpretation subject to review.

## Result

Replacing only the wavelength grid changes the fitted velocity even though the stellar flux, pixel locations and variance are held fixed. On the 19 pinned matched pairs behind the earlier [grid audit](../neid-drift-decomposition/), the mean differences are negative for both stars and on every pair. The pre-upgrade grid is registered to the late exposure using the blue ThAr orders; it is a proxy, not an independently rederived same-night ThAr solution.

| Comparison | Pairs | Self-template, broad window | Self-template, inner window | Order-center baseline |
|---|---:|---:|---:|---:|
| HD 185144, spring 2024 minus spring 2025 | 11 | −6.88 m/s | −5.72 m/s | −5.66 m/s |
| Tau Ceti, autumn 2023 minus autumn 2024 | 8 | −6.81 m/s | −5.84 m/s | −5.46 m/s |
| Tau Ceti, autumn 2023 minus autumn 2025, nominal | 4 | −8.57 m/s | −7.49 m/s | −10.18 m/s |
| Tau Ceti, isolated modified-calibration pair | 1 | −6.01 m/s | −17.79 m/s | −33.08 m/s |

Numbers are switch-band means minus half the sum of the blue and red control means. In the primary sample, the mean raw sensitivity of the seven switched orders is −6.76 m/s for HD 185144 and −6.89 m/s for Tau Ceti, before control subtraction. The scatter between individual pairs and the sensitivity to the fixed pixel windows are shown in [summary.json](summary.json), not taken as independent uncertainty estimates.

Four sets of non-overlapping same-month pair comparisons stay on the same side of the upgrade. The broad-window contrasts are +0.004 m/s (HD pre, five pairs), −0.228 m/s (HD post, five), +0.018 m/s (Tau pre, four) and −0.164 m/s (Tau post, four). All 18 placebo pairs are within ±1.50 m/s. These diagnostics reuse exposures from the cross-era test and do not establish independent significance.

The modified exposure particularly shows why the central wavelength or a fixed RV offset is not a reliable proxy for the full spectrum. The four nominal 2025 Tau pairs are an exploratory sensitivity check and share one 2023 observation with the 2023/2024 comparison. Keep the modified night separate from both nominal sets.

## Method and checks

- Load the original public [NEID L2 spectra](https://neid.ipac.caltech.edu/), v1.5.2 HR, G8 ESPRESSO archive mask. Hold fixed the 26 physical orders, the normalized later-exposure flux and the per-pixel weights. Inspect nominal calibration labels; permit LFCplusThArModified only in the separate stress run.
- At detector columns 3000:6000 take a median log-wavelength difference for each of the seven always-ThAr blue orders. Use the median across those orders to register the earlier grid to the later exposure with a single scalar. The blue controls are near zero partly by construction; the red controls are diagnostic, not a claim that the red grid should be unchanged.
- For each order, minimize the difference between the normalized spectrum on the registered grid and an interpolated copy of the same spectrum on the native grid. Fit a translation in `c × ln(lambda)`; a positive uniform injection recovers a positive translation. The broad window uses columns 1500:7500, the inner window 3000:6000. Weight squared residuals by capped normalized inverse variance, using the same valid-pixel mask and flux preprocessing for both grids. The center baseline reproduces the earlier median-wavelength calculation.
- Replacing a grid with itself and injecting ±30 m/s recover the expected shifts to within 0.005 m/s on every pair/order; actual maximum errors are in the JSON. This checks the shift/sign implementation, not instrument accuracy. All distinct FITS inputs were compared by SHA-256 with the repository's pinned observations. Control epochs are documented in the [NEID calibration history](https://neid.ipac.caltech.edu/docs/NEID-DRP/calibrations.html).

## Interpretation

This is a differential self-template measurement, not a reproduction of the archived cross-correlation function (CCF) or its absolute RV. We do not fit the G8 mask used by the archive; matching its header identifies the frozen sample. Pixel/line leverage, absorption blends, and distinctions in preprocessing matter. The projected shifts therefore cannot be applied as portable corrections or treated as estimates of the fraction of the stellar CCF shift caused by the laser comb. A hardware attribution needs the exact ThAr master and nightly calibration provenance or an independently validated rerun of the native DRP CCF with only the wavelength solution changed.

## Reproduction

Requires Python 3.11+, NumPy, SciPy, Astropy, and optionally `nexsci-rv` package for downloading missing public FITS. Run this from the repo or any directory. Each cache can point to the same directory.

```sh
bash research/neid-wavelength-swap/run_suite.sh /path/to/hd-cache /path/to/tau-cache /new/output/dir
# Append --download to retrieve missing public FITS.
```

The output folder contains the per-pair JSONs, regenerated summary, and a per-order CSV. Same-era pairs use adjacent dates within each month, separately per star and side of the upgrade, leaving the last date unused when odd. All pair lists are pinned. No row of the public-FITS data itself is redistributed.
