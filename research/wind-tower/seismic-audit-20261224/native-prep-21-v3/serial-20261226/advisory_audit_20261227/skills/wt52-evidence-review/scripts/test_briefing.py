"""Exercise real briefing inputs and reject in-memory counterexamples without modifying files."""
import argparse
import copy
import json
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import numpy as np

import audit_briefing as m


class BriefingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ROOT
        cls.result = m.audit(ROOT)
        cls.records = cls.result["maps"]
        cls.archive = ROOT / "stage2_transfer_20261229/meeting24/pptwork/OpenFAST_51061401275.zip"

    def test_native_controls(self):
        self.assertEqual((len(self.records), self.result["history_rows"]), (9, 1503))
        peaks = {(r["load"], r["part"]): r for r in self.records}
        self.assertEqual(peaks["WE", "FLANGE_SOLID"]["frame"], 242)
        self.assertAlmostEqual(peaks["WE", "FLANGE_SOLID"]["npz_MPa"], 354.027827, places=6)
        self.assertEqual(peaks["WE", "SSEG_01"]["frame"], 237)
        self.assertEqual(peaks["WE", "CSEG_31"]["frame"], 237)
        self.assertEqual(peaks["E", "CSEG_31"]["frame"], 254)
        self.assertEqual(peaks["E", "CSEG_31"]["common_frame"], 374)
        m.audit_claims(self.records, list(reversed(self.records)))

    def test_native_response(self):
        result = self.result["openfast"]
        self.assertEqual((result["samples"], result["valid_peak_intervals"]), (12001, 35))
        self.assertAlmostEqual(result["peak_period_frequency_Hz"], .13245033112582774)
        self.assertAlmostEqual(result["fft_Hz"], .13165569535869)

    def test_wrong_claims(self):
        cases = [
            ("WE", "FLANGE_SOLID", "t_s", 59.25),
            ("WE", "FLANGE_SOLID", "frame", 237),
            ("WE", "FLANGE_SOLID", "npz_MPa", 354.019943),
            ("WE", "FLANGE_SOLID", "file", "stress_FLANGE_SOLID_237.png"),
            ("W", "FLANGE_SOLID", "npz_MPa", 154.4349865),
            ("WE", "SSEG_01", "element", 50),
            ("WE", "CSEG_31", "integration_point", 2),
            ("E", "SSEG_01", "t_s", 93.50),
            ("E", "CSEG_31", "common_s", 63.50),
            ("W", "CSEG_31", "npz_MPa", float("nan")),
        ]
        for load, part, key, bad in cases:
            with self.subTest(load=load, part=part, key=key):
                claims = copy.deepcopy(self.records)
                row = next(r for r in claims if r["load"] == load and r["part"] == part)
                row[key] = bad
                with self.assertRaisesRegex(ValueError, key):
                    m.audit_claims(self.records, claims)
        with self.assertRaisesRegex(ValueError, "claim count"):
            m.audit_claims(self.records, self.records[:-1])
        with self.assertRaisesRegex(ValueError, "claim key"):
            m.audit_claims(self.records, self.records[:-1] + self.records[:1])

    def test_wrong_period_or_waveform(self):
        with zipfile.ZipFile(self.archive) as z:
            t, y = m.decode_outb(z.read("DTU_10MW_RWT.outb"))
            peaks = np.loadtxt(z.open("peak_times.csv"), delimiter=",", skiprows=1)
            report = json.loads(z.read("frequency_report.json"))
        for key, wrong in (("valid_peak_intervals", 36), ("peak_period_frequency_Hz", .1316557)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, key):
                m.decay(t, y, peaks, {**report, key: wrong})
        with self.assertRaisesRegex(ValueError, "samples"):
            m.decay(t[:-1], y[:-1], peaks, report)
        with self.assertRaisesRegex(ValueError, "peak times"):
            m.decay(t, y * .8, peaks, report)
        peaks[3, 0] += .05
        with self.assertRaisesRegex(ValueError, "peak times"):
            m.decay(t, y, peaks, report)

    def test_tampered_or_missing_sources(self):
        original = Path.read_bytes
        targets = [self.archive.name, "history3.csv", "locations.csv", "whole_frames.npz",
                   "viewer_proof.json", "viewer_receipt.txt", "stress_view.json",
                   "stress_WE_FLANGE_SOLID_242.png", "stress_CSEG_31_237.png"]
        for name in targets:
            def damaged(path):
                return b"corrupt" if path.name == name else original(path)
            with self.subTest(name=name), patch.object(Path, "read_bytes", damaged):
                with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                    m.audit(self.root)

        def missing(path):
            if path.name == "stress_E_SSEG_01_254.png":
                raise FileNotFoundError(path)
            return original(path)
        with patch.object(Path, "read_bytes", missing), self.assertRaises(FileNotFoundError):
            m.audit(self.root)

        def wrong_time(path):
            raw = original(path)
            if path.name == "map_peaks.csv":
                return raw.replace(b",242,60.5,", b",242,59.25,", 1)
            return raw
        with patch.object(Path, "read_bytes", wrong_time), self.assertRaisesRegex(ValueError, "t_s"):
            m.audit(self.root)


ROOT = Path(__file__).resolve().parents[4]
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, nargs="?", default=ROOT)
    ROOT = parser.parse_args().root
    unittest.main(argv=["test_briefing"], verbosity=2)
