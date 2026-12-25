<div align="center">

<img src="assets/banner.svg" alt="EmbedRankDrift · Separate feature distribution change from class-mixture shift." width="100%">

**Separate feature distribution change from class-mixture shift.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/EmbedRankDrift/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

## Why EmbedRankDrift?

- Site composition changes.
- One feature moves inside a class.
- A small stratum lacks comparison data.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · flagged_strata" width="100%">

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

<img src="assets/demo.svg" alt="EmbedRankDrift terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Compare class-and-acquisition-stratified exported embedding vectors using per-coordinate empirical Kolmogorov–Smirnov distance. Exact pooled sorted CDFs handle ties together; report maximum and mean coordinate shift per stratum.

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

reference/current rows with label, acquisition, vector of finite numbers; max_ks in [0,1], min_count>=2; common dimension, total<=20000 and at most 2 million scalar values.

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

Descriptive marginal drift, not p-values or multivariate equality; aligned embedding coordinates and independent samples matter. Missing/undersized strata fail.

## Related API

[SciPy two-sample KS](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html). The KS distance is established; this package uses it as an explicitly stratified descriptive feature-drift measure, without p-values.

## Development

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
