"""Regressions for mixture shift."""

import json
import unittest
from pathlib import Path

from embedrankdrift import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="mixture_shift"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class MixtureShiftTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("mixture_shift.report"))
        self.assertEqual(data, example())

    def test_mixture_can_fail_when_ks_is_zero(self):
        got = analyze(example(), ROOT)
        self.assertEqual(got["summary"]["flagged_strata"], 0)
        self.assertEqual(got["summary"]["mixture_tv"], 1 / 3)
        self.assertFalse(got["ok"])
        self.assertEqual([s["share_change"] for s in got["details"]["strata"]], [-1 / 3, 1 / 3])
        self.assertTrue(analyze(dict(example(), max_mixture_tv=1 / 3), ROOT)["ok"])

    def test_sample_counts_can_scale_without_mixture_shift(self):
        data = example()
        data["current"] = data["reference"] * 3
        got = analyze(dict(data, max_mixture_tv=0), ROOT)
        self.assertEqual(got["summary"]["mixture_tv"], 0)
        self.assertTrue(got["ok"])

    def test_disjoint_sites_and_insufficient_support(self):
        data = example()
        for obs in data["current"]:
            obs["acquisition"] = "other"
        got = analyze(dict(data, max_mixture_tv=1), ROOT)
        self.assertEqual(got["summary"]["mixture_tv"], 1)
        self.assertFalse(got["ok"])
        self.assertEqual(got["summary"]["flagged_strata"], 4)

    def test_ks_gate_and_bad_caps(self):
        data = example("flagged")
        self.assertFalse(analyze(dict(data, max_mixture_tv=1), ROOT)["ok"])
        for bad in [True, 1.01, -0.1]:
            with self.assertRaises(ValueError):
                analyze(dict(data, max_mixture_tv=bad), ROOT)
