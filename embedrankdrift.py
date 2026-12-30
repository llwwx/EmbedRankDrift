"""Separate feature distribution change from class-mixture shift."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "EmbedRankDrift"
TAGLINE = "Separate feature distribution change from class-mixture shift."


def _mixture(strata, reference_n, current_n, limit):
    """Total variation over the same label/acquisition strata as the KS checks."""
    cap = num(limit)
    if not 0 <= cap <= 1:
        raise ValueError("max_mixture_tv must be in [0,1]")
    distance = 0
    common = reference_n * current_n
    for row in strata:
        old, new = row["reference_n"], row["current_n"]
        change = new * reference_n - old * current_n
        row.update(
            reference_share=old / reference_n,
            current_share=new / current_n,
            share_change=change / common,
        )
        distance += abs(change)
    tv = distance / (2 * common)
    return {"mixture_tv": tv, "mixture_pass": tv <= cap}


def analyze(data, base_dir):
    from collections import defaultdict

    lim = num(data["max_ks"])
    minimum = integer(data.get("min_count", 2), 2, 20000)
    dimension = None
    if not 0 <= lim <= 1:
        raise ValueError("invalid threshold")
    a = rows(data, "reference")
    b = rows(data, "current")
    if not a or not b or len(a) + len(b) > 20000:
        raise ValueError("invalid dataset size")

    def parse(rr):
        nonlocal dimension
        out = defaultdict(list)
        for r in rr:
            k = (r["label"], r["acquisition"])
            v = r["vector"]
            if any(not isinstance(x, str) or not x for x in k) or not isinstance(v, list) or not v:
                raise ValueError("invalid feature record")
            if dimension is None:
                dimension = len(v)
            if len(v) != dimension or dimension * (len(a) + len(b)) > 2000000:
                raise ValueError("dimension or resource limit")
            out[k].append(tuple(map(num, v)))
        return out

    def ks(a, b):
        a = sorted(a)
        b = sorted(b)
        i = j = 0
        d = 0
        for v in sorted(set(a + b)):
            while i < len(a) and a[i] <= v:
                i += 1
            while j < len(b) and b[j] <= v:
                j += 1
            # Compare cumulative counts over one common denominator.
            # Rounding the two fractions separately can push ties over the limit.
            d = max(d, abs(i * len(b) - j * len(a)))
        return d / (len(a) * len(b)) if d else 0

    aa = parse(a)
    bb = parse(b)
    out = []
    bad = 0
    for k in sorted(aa.keys() | bb.keys()):
        x = aa.get(k, [])
        y = bb.get(k, [])
        d = {"label": k[0], "acquisition": k[1], "reference_n": len(x), "current_n": len(y)}
        if min(len(x), len(y)) < minimum:
            d.update({"pass": False, "reason": "insufficient_stratum"})
        else:
            distances = [
                ks(u, v) for u, v in zip(zip(*x, strict=True), zip(*y, strict=True), strict=True)
            ]
            d.update(
                {
                    "pass": max(distances) <= lim,
                    "max_ks": max(distances),
                    "mean_ks": sum(distances) / len(distances),
                    "coordinate_ks": distances,
                }
            )
        bad += not d["pass"]
        out.append(d)
    result = report(
        not bad,
        {"strata": len(out), "flagged_strata": bad, "dimension": dimension},
        {"strata": out},
    )

    if "max_mixture_tv" in data:
        shift = _mixture(out, len(a), len(b), data["max_mixture_tv"])
        result["summary"].update(shift)
        result["ok"] = result["ok"] and shift["mixture_pass"]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
