<div align="center">

<img src="assets/banner.svg" alt="EmbedRankDrift · Within-group ranks remain fixed as the label mix reverses" width="100%">

**Separate shifts in label and acquisition proportions from within-group changes in embedding coordinates.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/EmbedRankDrift/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

Two batches can pass every within-group check yet represent the population differently. Read the mixture test before treating a shift as a change in the features themselves.

## One minute · Unchanged features, different class proportions

At the same site, label A falls from 4 of 6 records to 2 of 6. Both within-label distributions stay fixed. `max_mixture_tv: 0.2` catches the change in sampling composition.

Run from the checkout with Python 3.11+. No install needed.

```bash
python embedrankdrift.py examples/mixture_shift.json --json
```

[Input](examples/mixture_shift.json) · [Full report](examples/mixture_shift.report.json) · Exit `1` · `summary`

```json
{
  "strata": 2,
  "flagged_strata": 0,
  "dimension": 1,
  "mixture_tv": 0.3333333333333333,
  "mixture_pass": false
}
```

The optional cap is an inclusive fraction in [0,1]. Total variation equals half the sum of absolute changes in stratum shares. `share_change` is current minus reference. All label/acquisition pairs contribute, including those absent on one side. The existing sample-count and KS gates remain separate. The statistic describes sample proportions and does not establish the cause of a shift.

<img src="assets/demo.svg" alt="mixture_shift.json · EmbedRankDrift terminal output and exit 1" width="100%">

## Why EmbedRankDrift?

- Site composition changes.
- One feature moves inside a class.
- A small stratum lacks comparison data.

<img src="assets/concept.svg" alt="Within-group ranks remain fixed as the label mix reverses" width="100%">

The two share changes are −1/3 and +1/3. Half the sum of their absolute values is **1/3**, above the 0.2 mixture limit. Both within-group KS statistics are zero.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python embedrankdrift.py examples/clean.json
python -m pip install .
embedrankdrift examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
embedrankdrift examples/flagged.json
```

## How it works

Group rows by `label` and `acquisition`. For each coordinate, advance both empirical CDFs through all tied observations before measuring the absolute gap. Its maximum is the two-sample Kolmogorov–Smirnov (KS) distance. Both KS and mixture total variation use integer counts with a common denominator before rounding. For example, a maximum gap between 3/5 and 4/5 passes `max_ks: 0.2`. Report the largest and mean coordinate distances per eligible stratum.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from embedrankdrift import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["current"] = [
    {"label": "A", "acquisition": "site1", "vector": [4, 0]},
    {"label": "A", "acquisition": "site1", "vector": [5, 0]},
    {"label": "A", "acquisition": "site1", "vector": [6, 0]},
    {"label": "A", "acquisition": "site1", "vector": [7, 0]},
]
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "strata": 1,
  "flagged_strata": 1,
  "dimension": 2
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
embedrankdrift examples/clean.json --json > report.json
```

## Input and output

Both `reference` and `current` need records with nonempty `label` and `acquisition` strings and nonempty finite numeric `vector` arrays of equal length. Combined limits are 20,000 rows and 2,000,000 scalars. Set `max_ks` in [0, 1] and integer `min_count` from 2 to 20,000 (default 2).

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `reference` | array (4) | array (4) |
| `current` | array (4) | array (4) |
| `max_ks` | `0.5` | `0.5` |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `strata` | `1` | `1` |
| `flagged_strata` | `0` | `1` |
| `dimension` | `2` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
embedrankdrift [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Align embedding coordinates and use independent samples. A missing or undersized stratum on either side fails the check, as does a coordinate distance above `max_ks`. Marginal distances cannot establish equality of the joint distributions.

## Related API

See [SciPy’s two-sample KS test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html) for the statistic. EmbedRankDrift uses the distance to describe feature drift within strata and does not report p-values.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
