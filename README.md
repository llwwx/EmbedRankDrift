# EmbedRankDrift

**Separate feature distribution change from class-mixture shift.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Compare class-and-acquisition-stratified exported embedding vectors using per-coordinate empirical Kolmogorov–Smirnov distance. Exact pooled sorted CDFs handle ties together; report maximum and mean coordinate shift per stratum.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
embedrankdrift examples/clean.json
embedrankdrift examples/flagged.json --json
```

Or run without installing: `python embedrankdrift.py examples/clean.json`.

## Input contract

reference/current rows with label, acquisition, vector of finite numbers; max_ks in [0,1], min_count>=2; common dimension, total<=20000 and at most 2 million scalar values. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from embedrankdrift import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
strata: 1
flagged_strata: 0
dimension: 2
exit: 0
```
### Flagged fixture

```text
strata: 1
flagged_strata: 1
dimension: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Descriptive marginal drift, not p-values or multivariate equality; aligned embedding coordinates and independent samples matter. Missing/undersized strata fail.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.

## Related API

[SciPy two-sample KS](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html). The KS distance is established; this package uses it as an explicitly stratified descriptive feature-drift measure, without p-values.
