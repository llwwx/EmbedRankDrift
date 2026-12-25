import random
import unittest
from pathlib import Path

from embedrankdrift import analyze


class CDFOracle(unittest.TestCase):
    def test_random_small_tied_samples(self):
        rng = random.Random(77)

        def row(x):
            return {"label": "a", "acquisition": "s", "vector": [x]}

        for _ in range(80):
            a = [rng.randrange(5) for _ in range(rng.randrange(2, 14))]
            b = [rng.randrange(5) for _ in range(rng.randrange(2, 14))]
            exact = max(
                abs(sum(v <= x for v in a) / len(a) - sum(v <= x for v in b) / len(b))
                for x in set(a + b)
            )
            actual = analyze(
                {"reference": list(map(row, a)), "current": list(map(row, b)), "max_ks": 1},
                Path("."),
            )["details"]["strata"][0]["max_ks"]
            self.assertAlmostEqual(actual, exact)
