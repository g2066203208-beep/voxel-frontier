# Supplementary scope gate: higher wind and earthquake evidence

**Date:** 2026-12-22  
**Purpose:** distinguish completed evidence from the remaining structural-analysis work requested in the current discussion. This note is an independent research record; it does not alter the formal thesis text or reclassify any advisor statement.

## Existing evidence that should be reused

The current thesis-workspace release already includes three wind-speed paired earthquake comparisons at 11.4, 15, and 19.202 m/s and seven earthquake records (42 reduced-order wind–earthquake combinations). Each wind case uses one wind realization, and the earthquake screening has known spectrum limitations. The completed 15 and 24 m/s normal-turbulence supplements are separate high-wind operating comparisons, each with one seed. Those cases are not a multi-seed extreme-wind design envelope.

References: PR [#70](https://github.com/g2066203208-beep/voxel-frontier/pull/70), [wind supplement README](https://github.com/g2066203208-beep/voxel-frontier/blob/main/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/wind/README.md), [seismic input review](https://github.com/g2066203208-beep/voxel-frontier/blob/main/research/wind-tower/manuscript-history/2026-12-20-multispeed/new21/seismic/README.md), and Issue #52 [scope comments](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7942274188) and [seismic/high-wind split](https://github.com/g2066203208-beep/voxel-frontier/issues/52#issuecomment-7942435955).

## Higher wind: what 70 m/s currently means

The archived 70 m/s study is a locked, feathered, fixed-geometry **steady aerodynamic load screen** using the IEC extreme-wind reference formulation as a research input. It is not a 70 m/s normal-turbulence operating point, and it is not a full-tower Abaqus response. A23 in the advisor transcript does not prescribe 70 m/s; the chosen speeds and parked orientations are research choices.

The local audit summary reports 114 converged OpenFAST static-pose cases across the stated 25/56/70 m/s sweeps and no-aero baselines. For 70 m/s, yaw +15 degrees and rotor azimuth 30 degrees give a reported horizontal resultant moment at the 112 m reference section of 130.5069 MN m; yaw 0 degrees at the same azimuth gives 30.4290 MN m. The audit says tower drag is separately integrated and that the reported residual checks test coordinate transfer and moment translation, not the aerodynamic model or tower structural response.

A material archive gap remains: the local `highwind70_audit_20261222/records.json` is zero bytes, although the README says raw `.out` text is retained there. Consequently the current CSV summary is not a complete raw-output archive. Two local ZIPs named for full-height loads/seismic inputs also fail ZIP central-directory/CRC reading and are not solver inputs. Do not claim Abaqus analysis or use either partial ZIP as evidence.

**Required next gate before structural use:** recover and verify the raw OpenFAST outputs and exact modified input files; confirm the parked state, yaw/azimuth, height reference, wind profile, units, coordinates, load application points and all six hub-load components; establish the matching full-height tower-drag series and mapping to the validated 158 m Abaqus baseline. Then run a single paired static-equilibrium or justified transient case, with consistent pre-stress/gravity state, and retain input/ODB/STA/MSG evidence. Keep it separate from the 15/24 m/s operating NTM cases. Do not combine the 70 m/s parked extreme with a rare earthquake by adding independent maxima; the simultaneous event and design basis need separate justification.

## Earthquake: screening correction and remaining gate

A new reproducible 9-candidate screen is included in `candidate_screen/`. It explicitly distinguishes the target label `I7R / EQ07` (legacy GeoNet event `2016p858000`, NNZ) from the candidate internal ID `EQ07` (EMSC event `20170118_0000034`, FEMA). The candidate SP02's vertical PGA is separated from horizontal PGA; its horizontal maximum is 2.4837 m/s² and vertical PGA is 2.8921 m/s² before scaling.

Against the historical I7R target and R4 first period 6.70376 s, the lowest 38-point RMS spectral-error diagnostic is SP02 at 43.27%, with a common scale of 0.4378. SP02 is a pulse-sensitivity candidate sampled at 0.02 s. The next lowest diagnostic, EQ05, is 47.91% and needs a scale of 93.75. The screen is reproducible but **does not select a record**: the target is not established as the project site-hazard target, no acceptance tolerance was predeclared, the RMS metric is grid-dependent, pulse and event-independence qualifications remain open, and the long-period structural model basis is not thereby validated. The source package itself labels all nine records as unapproved candidates and says it does not establish Jiayu design hazard.

The existing seven-record comparisons and EQ07 scenarios remain useful research-scenario results; the old R4 audit reports that legacy EQ07 at 0.40 s reaches only 40.38% of its stated target. This screen cannot repair that mismatch or elevate the old result to a code seismic check.

**Required next gate before new nonlinear Abaqus seismic runs:** establish the target spectrum and applicable hazard level for the study; define the period band and predeclared acceptance criteria; verify a candidate set of independent, appropriately classified, synchronized two-horizontal-component records and scale factors; audit input units/directions/time origins; then run a representative pure-earthquake case on an accepted/equilibrated structural model and verify the ODB/STA/MSG and energy/input response. Pair the corresponding wind–earthquake case only after the pure-earthquake input and structural response pass. Retain existing results instead of repeating the 42-case screening.

## Local verification and hashes

- Candidate source archive SHA-256: `89D25E81769F22481BAEF110EC0A41995902D3BC76725EC5442BA042496E8CA4`.
- Portable screen script SHA-256: `0DA5986B03CAC9BB3FA2789917AEE0BD9B9C2404D1C5AB599128B122AAD2D458`.
- Historical target spectrum CSV SHA-256: `F2E7BC357620493E4B7E75D5A359BEBB5D349C0A4CE551737D1D3973E270D240`.
- R4 mode table SHA-256: `E19EB49E0EA0344E1AB0A596AD39F1A5C62706609FE2C4013A3AEC4D8A4C1B2B`.
- Corrected screen CSV SHA-256: `B7F647BF8F6B2A72A0CC833994233EDA6EB09A0FB934DB9ACF289E0BBCB3BD2C`.
- The portable script was re-run against the local source and audit tables; the output matched the above CSV SHA-256. Python bytecode compilation passed. No Abaqus solver was started and no thesis manuscript was modified in this supplement.



