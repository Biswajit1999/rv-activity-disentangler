# NEID solar restart: a per-order calibration benchmark

**Biswajit Jana (Biswajit1999).** AI-assisted implementation; scientific interpretation remains subject to review.

## Question and evidence

Across the 2022 interruption, how large is the blue-versus-comb differential in the **published** solar order levels, and does it depend on a single order or weighting convention? This extends the repository's [common-date quality audit](../../scripts/neid-common-support.mjs) without reading drift into the already run-adjusted combined series.

[Ford et al., §§III.2 and III.6](https://arxiv.org/html/2408.13318) use the Penn State Research Pipeline on NEID DRP v1.3 products. They fit order-by-run levels and apply a run adjustment before their interday combination. Here we reanalyse the fitted levels, not the source exposures. The input CSVs are unchanged from [Ford et al., Zenodo 13363762, v0.1.0](https://doi.org/10.5281/zenodo.13363762), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The script checks the publisher's MD5 pins and records SHA-256 digests.

## Method

- Interpret each array entry using its physical order in the labelled weights table. Independently compare the unlabelled vectors to the labelled columns: the largest absolute differences are 0.027 and 0.022 m/s for Runs 1 and 2, respectively. Use the actual values from the fitted-offset arrays, not the comparison columns.
- Compute Run 1 minus Run 2 within each order. Use the existing broad blue comparison window restricted to the released order range (physical orders 123–157, approximately 395–510 nm) and Ford's reliable comb anchor (98–112). Include only positive interday-weight orders in the primary calculation. The six orders 113–118, which Ford flags for unreliable comb flux, are outside both groups and carry zero weights in this release. The band boundaries are not a claim that every blue order was exclusively ThAr-calibrated.
- Subtract the anchor's mean step from the blue mean step. The unweighted contrast is primary; compare published interday weights, group medians, 10% trimming and dropping one order at a time. These sensitivity checks are not confidence intervals: the released fitted levels share exposures and calibration and lack the covariance needed for such an interval.

## Result

| Calculation | Blue minus comb anchor, Run 1 minus Run 2 |
|---|---:|
| Equal weights (34 blue and 13 anchor orders) | +16.31 m/s |
| Published interday weights within each band | +15.73 m/s |
| 10% trimmed means | +15.30 m/s |
| Group medians | +14.84 m/s |
| Equal weights, each one-order removal | +15.12 to +16.73 m/s |

![Published solar offsets by physical order](audit.svg)

No tested single-order deletion or weighting choice changes the sign. This is an **order-mapping and sign benchmark**, not independent evidence for a calibration discontinuity or a transferable stellar correction. This study uses solar-feed data and a different reduction. The [NEID era documentation](https://neid.ipac.caltech.edu/docs/NEID-DRP/rveras.html) describes a v1.4 change to the pre-fire master-relative ThAr correction; compare with [Gupta et al.](https://arxiv.org/html/2506.23704v2#S3.SS3) only after matching pipeline assumptions and order support. Neither HD 185144 nor HD 95735 was measured in this benchmark. Do not fit a physical step to a combined product until its prior run corrections are checked.

## Reproduce

From the repository root, run `python scripts/audit_neid_solar_restart.py` (Python standard library only). It regenerates the JSON and SVG in this directory. The JSON contains individual order steps and all inclusion lists.
