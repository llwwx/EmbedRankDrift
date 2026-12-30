"""Regressions for mixture shift."""

import json
import math
import unittest
from fractions import Fraction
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

    @staticmethod
    def _rows(values, label="a"):
        return [{"label": label, "acquisition": "site", "vector": [v]} for v in values]

    def test_tied_cdf_threshold_is_inclusive_in_both_directions(self):
        left = self._rows([0, 0, 0, 1, 1])
        right = self._rows([0, 0, 0, 0, 1])
        for a, b in [(left, right), (right, left), (left * 3, right * 2)]:
            data = dict(reference=a, current=b[::-1], max_ks=0.2, max_mixture_tv=0)
            got = analyze(data, ROOT)
            self.assertTrue(got["ok"])
            self.assertEqual(got["details"]["strata"][0]["coordinate_ks"], [0.2])
            self.assertFalse(analyze(dict(data, max_ks=math.nextafter(0.2, 0)), ROOT)["ok"])

    def test_unequal_sample_sizes_against_fraction_oracle(self):
        for n in range(2, 8):
            for m in range(2, 8):
                a = [i % 3 for i in range(n)]
                b = [i % 2 for i in range(m)]
                gap = max(
                    abs(Fraction(sum(x <= v for x in a), n) - Fraction(sum(y <= v for y in b), m))
                    for v in set(a + b)
                )
                data = dict(reference=self._rows(a), current=self._rows(b), max_ks=float(gap))
                result = analyze(data, ROOT)
                self.assertEqual(result["details"]["strata"][0]["max_ks"], float(gap))
                self.assertTrue(result["ok"])

    def test_mixture_and_coordinate_limits_are_independent(self):
        data = dict(
            reference=self._rows([0] * 6) + self._rows([0] * 4, "b"),
            current=self._rows([0] * 8) + self._rows([0] * 2, "b"),
            max_ks=0,
            max_mixture_tv=0.2,
        )
        result = analyze(data, ROOT)
        self.assertEqual(result["summary"]["mixture_tv"], 0.2)
        self.assertTrue(result["ok"])
        self.assertFalse(analyze(dict(data, max_mixture_tv=math.nextafter(0.2, 0)), ROOT)["ok"])
