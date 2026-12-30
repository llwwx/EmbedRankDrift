<div align="center">

<img src="assets/banner.zh-CN.svg" alt="EmbedRankDrift · 分层内秩分布不变而类别占比反转" width="100%">

**把标签与采集来源的占比变化，同组内嵌入特征各维度的分布漂移区分开。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/EmbedRankDrift/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

两个批次即使分层检查全部通过，其样本组成也可能不同。把偏移归因于特征变化前，可先查看构成检验。

## 一分钟上手 · 特征没变，类别比例变了

同一站点的 A 类样本从 6 条中的 4 条降到 2 条。两个组内的特征分布均未改变，设置 `max_mixture_tv: 0.2` 可以发现抽样构成已变。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python embedrankdrift.py examples/mixture_shift.json --json
```

[完整输入](examples/mixture_shift.json) · [完整报告](examples/mixture_shift.report.json) · 退出码 `1` · `summary`

```json
{
  "strata": 2,
  "flagged_strata": 0,
  "dimension": 1,
  "mixture_tv": 0.3333333333333333,
  "mixture_pass": false
}
```

可选门槛取 [0,1] 内的值，含边界。总变差为各分层占比变化绝对值之和的一半。`share_change` 按当前占比减参考占比计算。每个类别与采集来源组合都参与统计，包括只在一侧出现的组合。原有样本量和 KS 检查独立保留。该统计量描述样本构成，不能据此推断变化原因。

<img src="assets/demo.zh-CN.svg" alt="mixture_shift.json 的终端结果及退出码 1" width="100%">

## 为什么用 EmbedRankDrift

- 站点构成变化。
- 同一类别的某个特征发生偏移。
- 小分组缺乏比较样本。

<img src="assets/concept.zh-CN.svg" alt="分层内秩分布不变而类别占比反转" width="100%">

两组占比分别变化 −1/3 和 +1/3。变化量绝对值之和的一半为 **1/3**，超过 0.2 的构成上限。两组内的 KS 统计量均为零。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python embedrankdrift.py examples/clean.json
python -m pip install .
embedrankdrift examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
embedrankdrift examples/flagged.json
```

## 工作原理

按 `label` 和 `acquisition` 分层。逐维按数值顺序推进两组经验分布函数，处理完同一取值的全部观测后再计算绝对差。差值最大值即双样本 Kolmogorov–Smirnov（KS）距离。KS 和分层占比的总变差都先将整数计数通分，再换算成小数。例如，最大差值来自 3/5 与 4/5 时，能通过 `max_ks: 0.2` 的检查。每个样本量达标的分层报告各维距离的最大值和平均值。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "strata": 1,
  "flagged_strata": 1,
  "dimension": 2
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
embedrankdrift examples/clean.json --json > report.json
```

## 输入与输出

`reference` 和 `current` 均须包含记录。每条记录的 `label`、`acquisition` 为非空字符串，`vector` 为非空有限数值数组，全部记录维度一致。两侧合计最多 20,000 行、2,000,000 个标量。`max_ks` 位于 [0, 1]，整数 `min_count` 取 2 至 20,000，默认 2。

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `reference` | 数组 (4) | 数组 (4) |
| `current` | 数组 (4) | 数组 (4) |
| `max_ks` | `0.5` | `0.5` |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `strata` | `1` | `1` |
| `flagged_strata` | `0` | `1` |
| `dimension` | `2` | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
embedrankdrift [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

请对齐嵌入坐标并使用独立样本。任一侧分层缺失、样本量不足，或任一维距离超过 `max_ks`，都会使检查失败。各维边缘分布的距离不能证明联合分布相同。

## 相关接口

统计量说明见 [SciPy 双样本 KS 检验](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html)。EmbedRankDrift 用该距离描述各分层内的特征漂移，不报告 p 值。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
