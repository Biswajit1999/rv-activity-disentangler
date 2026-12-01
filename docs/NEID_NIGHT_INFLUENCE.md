# NEID UTC-date influence audit (2026-12-01)

This extension uses the existing 2,000-row public NEID Level-2 metadata sample and its 635 accepted exposures. It is a sensitivity check, not a new archive query or independent instrument comparison.

Group by the UTC calendar date in the archive timestamp. Use unweighted population RMS about the sample mean, scaled median absolute deviation (1.4826 × MAD), and leave-one-date-out RMS. Partition the total variance exactly into within-date and between-date terms, weighted by exposure counts. These are descriptive statistics; serial dependence and only four observing dates prevent treating exposures as independent for inference.

The full RMS is 6.96255 m/s and scaled MAD is 1.77912 m/s. Omitting 2022-05-03 leaves 465 exposures with RMS 1.23712 m/s (82.23% lower). Within-date variance is 42.79036 (m/s)^2; between-date variance is 5.68670 (m/s)^2 (11.73% of total). The unusual date has RMS 12.54708 m/s; the analysis does not establish its physical cause or justify removal from the primary sample.

Reproduce from the repository root:

```sh
node scripts/neid-night-influence.mjs
node --test tests/neid-night-influence.test.mjs
```

[Machine-readable result](../research/neid-night-influence.json). The equivalent numerical calculation was executed on the retained JSON; standalone Node execution and remote CI have not been verified. No new spectra were downloaded. AI-assisted development; scientific review remains necessary.
