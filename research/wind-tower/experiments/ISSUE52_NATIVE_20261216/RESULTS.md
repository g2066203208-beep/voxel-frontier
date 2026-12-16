# Issue 52 | RNA independent shaft native verification

Source branch input commit: `aeb47ebdcc7fedcd78282f012bb3a6b2fc9249a9`. Abaqus/Standard 2025 RELr427, Windows, Intel Core i9-10900K (10 physical / 20 logical cores), solver used 2 CPUs, 31.8 GiB visible memory, about 17.5 GiB free on C: before the runs.

The two source INPs match their README SHA-256 values. Both unchanged source files fail native Data Check with the same fatal error: no active material with nonzero density for the General Dynamic step. The original DAT and MSG are retained in each solver archive.

The corrected run copies are isolated under `spin/native.inp` and `gravity/native.inp`. They transfer 1 kg from the already fixed 446040 kg nacelle reference-point mass to a centered 1 m T3D2 carrier with 8000 kg/m³ density and 0.000125 m² area. Total RNA mass remains unchanged. Rotor masses, 155 mass features, 155 rotary-inertia features, 150 B31 beams, and 150 beam MPCs remain present. This is a diagnostic correction for the active-density requirement, not a production nacelle structural model.

## Spin-only native result

Data Check and the full 10.000 s Standard analysis completed. The ODB has 201 spin-step field frames. The original read-only audit script passed all six kinematic checks. Final connector rotation is 9.8017692566 rad, compared with 9.8017690792 rad commanded. Final angular speed is 1.005309701 rad/s. Maximum translation closure between hub and bearing is 9.41e-20 m, maximum rigid root trajectory discrepancy is 1.791e-6 m, and maximum nacelle translation is 2.24e-32 m. There were no cutbacks, analysis errors, or numerical problem warnings. The 5.9126e8 N·m maximum connector torque is retained as a diagnostic reaction and is not interpreted as a realistic turbine drive torque.

## Gravity then spin native result

Data Check and both analysis steps completed. The spin step reached 10.000 s and has 201 field frames. An independent sum of the 155 original point masses gives 676727.2338445096 kg and 6638694.164014639 N weight at 9.81 m/s². The locked-gravity nacelle RF2 is 6638694.0 N, with a 0.164 N difference and 2.471e-8 relative error. Rotation and hub/root kinematics agree with the spin-only result. There were no cutbacks, analysis warnings, or errors.

Input processing warnings remain visible and archived. They include a connector node without attached point mass or rotary inertia, rotary-inertia orientation output treatment, a local connector direction default, exact output time requests, and pre-existing beam direction/curvature warnings. They are not silently cleared or treated as engineering validation.

## Scope

These tests verify the isolated RNA shaft kinematics and the locked-RNA gravity reaction only. They do not validate tower coupling, aerodynamic loads, a controller or drive torque, rotating-configuration load mapping, fatigue, or full-turbine operating response. The branch and Issue remain open for ChatGPT review and any follow-up findings.

The complete ODBs, original and corrected INPs, solver files, histories, audits, frame images, scripts, and SHA-256 index are in the attached release asset. Its downloaded bytes passed CRC validation and all 50 indexed internal SHA-256 checks. Archive SHA-256: `5691b357577da21a6e1d2a960eaaeba2a842d4f8edb19d1dbab02f9346b6f4e2`.

