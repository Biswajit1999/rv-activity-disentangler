# NEID UTC-date influence audit (2026-12-01)

This extension uses the existing 2,000-row public NEID Level-2 metadata sample and its 635 accepted exposures. It is a sensitivity check, not a new archive query or independent instrument comparison.

Group by the UTC calendar date in the archive timestamp. Use unweighted population RMS about the sample mean, scaled median absolute deviation (1.4826 × MAD), and leave-one-date-out RMS. Partition the total variance exactly into within-date and between-date terms, weighted by exposure counts. These are descriptive statistics; serial dependence and only four observing dates prevent treating exposures as independent for inference.

The full RMS is 6.96255 m/s and scaled MAD is 1.77912 m/s. Omitting 2022-05-03 leaves 465 exposures with RMS 1.23712 m/s (82.23% lower). Within-date variance is 42.79036 (m/s)^2; between-date variance is 5.68670 (m/s)^2 (11.73% of total). The unusual date has RMS 12.54708 m/s; the analysis does not establish its physical cause or justify removal from the primary sample.

Reproduce from the repository root:

```sh
node scripts/neid-night-influence.mjs
npm test -- tests/neid-night-influence.test.mjs
```

[Machine-readable result](../research/neid-night-influence.json). The equivalent numerical calculation was executed on the retained JSON; the standalone calculation was verified, but the prior CI run failed because a node:test suite was discovered by Vitest. The suite now registers with Vitest; the updated remote run must be checked separately. No new spectra were downloaded. AI-assisted development; scientific review remains necessary.

## Short-lag repeatability extension (protocol, 2026-12-02)

Question: does increasing the S/N threshold improve short-lag repeatability on each UTC observing date, rather than only reducing the pooled scatter? Existing solar-quality literature already establishes the importance of observing conditions, so this is a bounded reproducibility check, not a claimed new effect. Search on 2 December: web-indexed ADS/arXiv and official NEID documentation for NEID solar RV quality, S/N, differential extinction, and contemporaneous HARPS-N. Sources: Lin et al. (2022), https://arxiv.org/abs/2112.05711; https://arxiv.org/abs/2408.13318; Collier Cameron et al. (2019), https://doi.org/10.1093/mnras/stz1215; https://arxiv.org/abs/2510.27635; archive https://neid.ipac.caltech.edu/help_solar.php. Independent HARPS-N is a relevant follow-up, but no matched exposure series is used in this test.

Before computing: retain the existing analysisPass sample, sort each UTC date by BJD, construct disjoint adjacent pairs in chronological order (indices 0–1, 2–3, etc.), and retain only lags from 60 through 180 seconds inclusive. Apply S/N cuts 10, 100, 200 and 400 to both endpoints of those fixed pairs, without re-pairing. Report per-date count, median absolute RV difference divided by sqrt(2), and median absolute difference divided by quadrature formal errors. Treat groups below 10 pairs as descriptive sparse groups; compare each date with its own baseline, not a pooled claim. A lower strict-cut statistic on every adequately sampled date would support consistent descriptive improvement; otherwise retain mixed or inconclusive outcomes. No p-values: time correlations and quality selection remain. The TOP 2000 query is capped and not necessarily complete for the requested interval. No causal attribution to clouds or activity without independent data.

### Short-lag results (same study)

264 disjoint pairs satisfy the 60–180 s interval from 635 accepted records. The 3 May median absolute difference / sqrt(2) falls from 4.24264 m/s (74 pairs) to 2.05061 m/s (36 pairs) at S/N 200; at S/N 400 no pair remains. For 30 April, 1 May and 2 May the corresponding S/N 10 to 400 values are 0.63640 to 0.56569 (58 to 33 pairs), 0.63640 to 0.60104 (67 to 52), and 0.56569 to 0.56569 (65 to 41). Thus the predefined criterion for consistent strict-cut improvement is not met, and the worst date cannot be evaluated at the strict cut. The 3 May formal-error-normalized median remains 6.89 at S/N 200; uncertainty calibration, short-period solar variability, or observing systematics may contribute. The diagnostic is not a formal estimate of photon noise. No independent solar feed or pyrheliometer data are matched in this run.

Reproduce: `node scripts/neid-short-lag.mjs`; `npm test -- tests/neid-short-lag.test.mjs`. [Numerical ledger](../research/neid-short-lag.json). The calculation, fixed-pair analytic fixture and common RV-offset invariance were executed in JavaScript; the standalone Vitest suite and latest remote workflow require separate confirmation. Input Git blob and query checksum recorded in JSON. AI-assisted implementation, scientific review required.
