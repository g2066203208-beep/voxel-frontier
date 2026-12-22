# Preliminary nine-record spectrum screen (reproducibility copy)

This is an exploratory diagnostic, not formal earthquake-record selection, a code-compliance certificate, or a structural response result.

The target is the historical I7R spectrum for legacy record GeoNet `2016p858000`, station `NNZ`. The candidate with internal ID `EQ07` in the nine-record package is a different event, EMSC `20170118_0000034`, station `FEMA`. Internal IDs are not event identities.

The screen interpolates each candidate's 5%-damped RotD50 spectrum to the 30 recorded R4 modal periods and applies a common scalar to match the first-period target. It reports equal-point RMS relative error over 38 points from `0.2*T1` to `T1`, plus separate horizontal and vertical PGA values. This diagnostic period band and equal weighting were chosen for screening; they are not a standard acceptance rule. The historical I7R spectrum is not a demonstrated site-hazard-compatible target for this project. Large scaling factors and mismatches remain unresolved.

## Inputs

- Candidate source package: `public/thesis-studio/seismic-archive/T079_NINE_REAL_SOURCE_CANDIDATES.zip` in the repository. The ZIP contains `NINE_SOURCE_CANDIDATES.json` and the source-record subdirectories.
- Target spectrum and mode tables: `research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/seismic/spectrum.csv` and `R4_modes.csv`.

## Reproduction

Extract the candidate ZIP and pass the directory containing `NINE_SOURCE_CANDIDATES.json` as `--candidate-root`. From the repository root, run:

```powershell
python research/wind-tower/manuscript-history/2026-12-22-highwind-seismic-supplement/candidate_screen/screen_r4_modes_v2.py `
  --candidate-root <extracted-candidate-directory> `
  --audit-root research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/seismic `
  --output <output-directory>/nine_candidate_R4_legacy_I7R_target_screen_v2.csv
```

Expected output SHA-256: `B7F647BF8F6B2A72A0CC833994233EDA6EB09A0FB934DB9ACF289E0BBCB3BD2C`.

## Reading the result

SP02 has the lowest RMS diagnostic (43.27%), but it is explicitly a pulse-sensitivity candidate, has 0.02 s source sampling, and does not meet any predeclared project acceptance criterion. It is not recommended or selected as the formal record. Candidate EQ05 is next by this particular RMS diagnostic (47.91%) but needs a very large common scale (93.75). No result here closes site hazard, record independence, pulse classification, target-spectrum adequacy, or nonlinear structural response.
