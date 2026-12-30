"""Replay core calculations or audit the unpruned numerical supplement offline."""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--result-dir", type=Path, default=ROOT / "replayed")
    parser.add_argument(
        "--full",
        type=Path,
        help="Directory with response_005.npz and monitor_transfer.npz, optionally fieldspot_full.npz and height_response.npz",
    )
    parser.add_argument(
        "--check", action="store_true", help="Compare all recomputed CSVs to the published tables"
    )
    args = parser.parse_args()
    if args.workers < 1:
        parser.error("--workers must be positive")
    out = args.result_dir.resolve()
    if out == (ROOT / "results").resolve():
        parser.error("Keep the reference results unchanged. Choose another output directory.")
    out.mkdir(parents=True, exist_ok=True)
    inputs = args.full.resolve() if args.full else None
    if inputs and not all(
        (inputs / name).is_file() for name in ("response_005.npz", "monitor_transfer.npz")
    ):
        parser.error("Both supplementary NPZs are required with --full")
    env = dict(
        os.environ,
        OPENBLAS_NUM_THREADS="1",
        OMP_NUM_THREADS="1",
        MKL_NUM_THREADS="1",
        VECLIB_MAXIMUM_THREADS="1",
        NUMEXPR_NUM_THREADS="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    started = time.monotonic()

    def python(*cmd):
        print(">>>", *cmd, flush=True)
        subprocess.run([sys.executable, "-B", *cmd], env=env, check=True, cwd=ROOT)

    def step(name, *extra, workers=False):
        worker_flags = ["--workers", str(args.workers)] if workers else []
        python("src/" + name + ".py", "--result-dir", out, *worker_flags, *extra)

    python("-m", "unittest", "discover", "-s", "tests", "-v")
    step("study", workers=True)
    step("sensitivity", workers=True)
    step("verify_certificate")
    step("allocation", workers=True)
    step("verify_allocation")
    opt = ["--response", inputs / "response_005.npz"] if inputs else []
    step("coarse", *opt, *(["--archive", out / "stress_coarse.npz"] if inputs else []), workers=True)
    step(
        "mixed",
        "--reference",
        out,
        *opt,
        *(["--archive", out / "stress_frontier.npz"] if inputs else []),
        workers=True,
    )
    step("verify_mixed", workers=True)
    if inputs:
        step("verify_mixed", *opt, workers=True)
        step("stress_operator", "--input", inputs / "monitor_transfer.npz")
    step("pilot", *(["--extra", inputs / "monitor_transfer.npz"] if inputs else []))
    step("calibration", *(["--extra", inputs / "monitor_transfer.npz"] if inputs else []))
    if inputs:
        step("transfer_test", "--extra", inputs / "monitor_transfer.npz")
    step("check_exclusion", *(["--extra", inputs / "monitor_transfer.npz"] if inputs else []))
    raw_height = inputs / "height_response.npz" if inputs else None
    step("kinematics", *(["--extra", raw_height] if raw_height and raw_height.is_file() else []))
    step("spatial")
    step("verify_spatial")
    spot = inputs / "fieldspot_full.npz" if inputs else None
    step("fieldspot", *(["--full", spot] if spot and spot.is_file() else []))
    for script in (
        "plate_study",
        "circumference",
        "line_driver",
        "transfer_check",
        "secant",
        "build_tables",
    ):
        step(script)
    if args.check:
        import pandas as pd

        skip = {"direct_check", "direct_peaks", "spectra_open"}
        if not inputs:
            skip |= {
                "excluded_load",
                "residual_terms",
                "verified_mixed_raw",
                "timing_detail",
                "tensor_transfer",
                "tensor_traces",
                "calibration_three",
                "pilot_three_scores",
                "pilot_three_basis",
                "pilot_three_series",
            }
        count = 0
        for truth in sorted((ROOT / "results").glob("*.csv")):
            if truth.stem in skip:
                continue
            new = out / truth.name
            print("validating", new.name, flush=True)
            pd.testing.assert_frame_equal(
                pd.read_csv(new),
                pd.read_csv(truth),
                check_dtype=False,
                check_exact=False,
                rtol=1e-7,
                atol=5e-9,
            )
            count += 1
        if count != (68 if inputs else 58):
            raise RuntimeError("incomplete reference set")
        print(f"Verified {count} reproduced tables.")
    print(f"Complete in {time.monotonic() - started:.1f} seconds.")


if __name__ == "__main__":
    run()
