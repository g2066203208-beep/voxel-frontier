# 70 / 56 m/s steady EWM: A100 and IR120 pre-solver package

## What is included

- A100_EWM_STATIC.inp and IR120_EWM_STATIC.inp: standalone Abaqus/Standard input decks, each contains the exact inherited PT_BALANCE and Gravity general steps, then four independent linear static perturbation steps in the order S70_M_CONTROL, S70_F_CONTROL, S56_M_CONTROL, S56_F_CONTROL. One initial equilibrium per construction. No new frequency extraction, no seismic step, no 600 s fabricated wind history.
- channel_mapping.csv: actual W19 parent CLOAD target, DOF, signed per-node coefficient, ring population and centroid. control_load_readback.csv: 1,200 model/case/channel rows checked against the generated INP.
- all_56_poses_actual_deck_projection.csv: 112 model/pose checks (56 steady aerodynamic poses x 2 constructions), using the real ring locations and original coefficients. Only the four priority poses per construction are in the two executable candidate decks; full data are retained for future selection.
- preflight.json and file_manifest.json: parent identities and generated file hashes. build_static.py is the reproducible builder, not the solver.
- RUN_STATIC.ps1: local non-destructive launch helper. extract_static.py: read-only ODB extraction of total (base+perturbation) stress and displacement, section/ring and support results, to be run only with a completed native ODB.

## Local execution (D drive, licensed Abaqus)

Extract the package to a new directory on D:, e.g. D:\WT52\EWM_STATIC. Use an Abaqus command-enabled PowerShell. Verify SHA-256 of the zip against package_receipt.json and keep file_manifest.json. Start with:

```powershell
.\RUN_STATIC.ps1 -Model A100 -Cpus 4 -MemoryMB 3600
```

This runs Data Check only. Review every warning and error in the new DC folder; a script exit code is not sufficient by itself. Then, **only after checking the native Data Check**, run:

```powershell
.\RUN_STATIC.ps1 -Model A100 -Solve -Cpus 4 -MemoryMB 3600
.\RUN_STATIC.ps1 -Model IR120 -Cpus 4 -MemoryMB 3600
# Review the IR120 Data Check before issuing the next command.
.\RUN_STATIC.ps1 -Model IR120 -Solve -Cpus 4 -MemoryMB 3600
```

CPU and memory are local choices (defaults consistent with the former job); adjust to actual hardware/license. The launch script refuses existing job directories and non-D: paths, preserves existing data and requires a successful Data Check receipt for an explicit solve. It never deletes ODBs. After a successful native solve, use the extraction script (see the launch log for the exact path):
```powershell
abaqus python extract_static.py <new-run.odb> <output-dir>
```

## Research interpretation and acceptance

Abaqus 2025 *STEP, PERTURBATION and *STATIC: https://docs.software.vt.edu/abaqusv2025/English/SIMACAEANLRefMap/simaanl-c-linearnonlinear.htm and https://docs.software.vt.edu/abaqusv2025/English/SIMACAEKEYRefMap/simakey-r-static.htm . The load is the external wind increment about the gravity/prestress equilibrium; outputs in each perturbation step are increments, not totals. Add the actual Gravity-frame stress tensors and displacement vectors at the same material/node IDs once before computing invariants; never add two von Mises maxima. The raw Abaqus Viewer perturbation S contour is NOT a total-stress contour. There is no time-dependent tower acceleration in this steady static procedure.

Preserve original physical structure and original RNA orientation. Aerodynamic yaw/azimuth load is transferred to the original nominal RNA reference (0,160,0) m. No model reassembly or orientation-dependent structural mass/rigidity change is claimed. Parent model includes its original connection assumptions. A100 and IR120 have independently established initial states; check PT and Gravity against their archived balances (48.900697 and 49.008021 MN tendon force respectively at Gravity end, from previously solved cases), verify finite stress, RF and displacement, and re-check actual sum of support reactions against applied horizontal force and base moment. Discrepancies or missing fields must be reported, not filled. Four poses are external-force/moment controllers, not proven local stress controllers. If comparison identifies a controlling near-yield/over-yield region, a separate validated nonlinear general-static or dynamic case is necessary before physical damage, cracking, yielding, connection slip or failure can be asserted. No fatigue, no independent anchor study.

Seven-degree rare earthquake A100/IR120 14 solves and their extracted frame data are complete (Issue #52 comments 7993991400, 7995064505), not part of this new solver queue. Google Drive 1.91 GB extraction folder: https://drive.google.com/drive/folders/1fbvYdmXEctUeB0EZBxiNLdO2eqim6hpe . These are extracted fields, not complete ODB backups. The latest 40/50 m/s turbulent EWM batch is separately running in Actions 51336939541; this static package does not claim any of those future dynamic inputs are finished.

Cloud verification is text/geometry/load mapping only; there is no Abaqus license on the GitHub runner. Native Data Check, solve, and native ODB postprocessing must be verified locally. Do not report this package as a completed structure analysis.
