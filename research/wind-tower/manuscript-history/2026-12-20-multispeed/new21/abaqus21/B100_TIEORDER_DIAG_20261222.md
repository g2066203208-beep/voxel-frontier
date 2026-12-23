# B100 tie-order diagnostic and anchor-response audit (2026-12-22)

## Scope and result status

This is an isolated diagnostic of the B100 H2 local mesh, not a formal-model change. The source B100 input/ODB and the H2 input/ODB were read only. A separate copy changed only the order of the two `*Tie` surface pairs and was solved with Abaqus/Standard 2025. `J112B100TIEORDER_RUN` reached `THE ANALYSIS HAS COMPLETED SUCCESSFULLY`; `.log` reports 916 s wall time, 14 automatic cutbacks, 139 analysis warnings, and zero errors. Completion does not validate the result.

## Gravity end-state comparison

| Model | 36-tendon total force (MN) | flange max PEEQ | maximum Euclidean `|U|` across 144 flange anchor nodes (m) |
|---|---:|---:|---:|
| Original coarse B100 | 48.900697 | 0.00152134 | 0.0519358 |
| Refined H2, original tie order | 26.771822 | 51.65546 | 0.7260136 |
| Refined H2, swapped tie order | 26.771769 | 51.67020 | 0.7261278 |

Swapping tie order changes the tendon force by −0.000198%, maximum flange PEEQ by +0.0285%, and maximum anchor-node displacement magnitude by +0.0157% relative to H2. It therefore does not materially change the anomalous H2 state. Relative to the coarse B100 model, H2 loses 45.25% of the end-state tendon force and its maximum anchor-node displacement magnitude rises by a factor of 14.00. The maximum is the Euclidean norm of U over the 144 flange anchor nodes; for node 8400 specifically, Gravity U is `(−0.00097, −0.03974, −0.03333) m` coarse and `(0.28326, −0.63222, 0.12233) m` H2.

The anomaly is already present at the end of `PT_BALANCE`, before gravity: total tendon force is 49.444393 MN (coarse) versus 27.314651 MN (H2) and 27.314653 MN (tie-order diagnostic). The refined model's maximum PEEQ is 51.655–51.670 in element 40124, integration point 7. Its element centroid is approximately `(1.3152, 112.0917, −1.1181) m`, radius 1.7262 m. This element contains flange anchor node 8400 (`FL_A02_1`), at approximately `(1.3195, 112.1000, −1.1266) m`.

## What the tie diagnostic established

The swapped-order run's ODB contains 8,748 nodes in `WarnNodeMissMainIntersect`; all belong to `FLANGE_SOLID-1` at `y=112.1 m`. A coordinate screen gives radii 1.5996–2.4850 m; 8,532 are inside `r=2.424 m`, 192 lie between 2.424 and 2.484 m, and 24 exceed 2.484 m. This identifies an oversized secondary surface for the steel-foot tie as a separate input-quality issue. The radial screen is not an exact surface-overlap test, and the warning is not proof that this caused the anchor response. The PEEQ hotspot is at radius 1.726 m, well inside the nominal steel-foot radius band, and the swap does not improve the state.

The unchanged source deck includes 108 `*Equation` constraints: three translational equations per tendon, each relating its top node to four flange anchor nodes with coefficients near 0.25. Across all 36 groups, the four-node projected footprint is approximately 0.00089997 m² (900 mm²), centered at radius 1.74994 m. ODB displacement residuals for the 108 equations are at most 2.31e−8 m in the tie-order Gravity frame; the coefficient-sum error is at most 1.11e−16. The equations are active and numerically satisfied, so the large movement is not an unconstrained tendon top. The PEEQ hotspot shares node 8400 with the four-node `FL_A02` group. This associates the response with local anchor transfer, but it does not yet prove a root cause.\n\nThe source ODB has only four parts/instances (`CSEG_31`, `FLANGE_SOLID`, `PT_36X15P2`, `SSEG_01`); the tendon-to-flange transfer is represented by one T3D2 element per eight-strand bundle and four-node equations. There is no separately inspectable anchor-plate part/contact pair in this local model. The 2025 published comparator by Dong et al., *Structural Analysis Methods and Key Influencing Factors on the Performance of Segmented Steel–Concrete Hybrid Wind Turbine Towers*, Buildings 15(20), 3786, DOI `10.3390/buildings15203786`, models a separate embedded anchor plate, contact, and strand-end coupling at holes. It also uses 36 bundles of eight strands and a 112.28 m / 31-section concrete tower, but it is a 5 MW project, not a validation of the present 10 MW structure. It is a useful modeling comparator, not a parameter source to copy. A rough load/area scale using the projected 900 mm² patch is about 826 MPa per patch at the H2 Gravity mean strand force, but this is not an Abaqus bearing-stress result because the projected nodal quadrilateral is not a verified physical bearing area.

## Engineering disposition and next experiment

Do not report H2 as mesh-converged and do not use its plastic-strain field as a physical damage result. The approximately 0.726 m maximum anchor-node displacement magnitude (node 8400 has `U_y=−0.6322 m`) occurs in a model using `nlgeom=NO`, so the linear-geometry assumption is violated and the displacement response is not acceptable for formal interpretation. The failed plasticity-integration warnings further limit the local PEEQ field.

Next, compare the four-node coupling footprint in this local INP against the actual anchorage/embedded-plate geometry in the project source and the closest published design. The ODB audit has already verified all 36 equations and their kinematic residuals; the cut-boundary interpolation remains within the previously recorded 1.9e−9 m at the checked end frames. Do not tune material, pretension, or contact to force agreement. If the current geometry is only a global equivalent, keep it for global quantities and exclude the singular anchor neighborhood from local damage claims. If the intended study requires local anchor stresses, only add/regularize an anchor bearing model using documented geometry and then rerun B100 as an isolated comparison. B120 and another mesh level remain on hold until this is resolved.

## Reproducibility files

- `extract_tieorder_compare.py` reads the three ODBs read-only and writes `tieorder_diagnostic_20261222.json`.- `audit_anchor_equations.py` checks all 36 tendon groups, the 108 equation residuals, and the projected four-node patch geometry; output is `anchor_equation_audit_20261222.json`.
- INP SHA-256: coarse `7b9d279f99e9006299c0980e94bcdb57fe94349f18c7fea7a712b09755d2f59d`; H2 `cb5f9a4b339bbc7e9db2183773537a823aab6f51a75ac7057a25849ba34de0e4`; tie-order diagnostic `d01ad5bbcfe0c72ae46f68f220809c1ef1ba8aa2c1cc0beafa76edc41a603e9e`.
- ODB SHA-256: coarse `27dc5d3be22504abbd958759d48e0f8c64212cde4dce2ee82c70fdfb13ea42fc`; H2 `aac20b404f05ab8283f6c082eee5d4ebef0146ce511dcc12fd30637ec01ef2e0`; tie-order diagnostic `22fec4e62ec18969f44ad4bf3db5c83229197a0163e4bbb1d87d9336625e329d`.
- Native files remain under `D:\WT52\J112Mesh22\cases\B100_H2` and `B100_TIEORDER_DIAG`; no original model or ODB was overwritten. The evidence package `J112_B100_TIEORDER_DIAG_20261222.zip` was uploaded to the existing draft Release `windtower-advisor-native-20261216` (asset size 77,802,227 bytes; SHA-256 `842380e773076650529f6a9ce98e0bd65d562c0a4723163f78213ac04d70c141`). It contains the source/H2/tie-order inputs, ODBs, solver `.dat/.msg/.sta/.log`, extraction scripts, and data; remote readback verification is in progress.




