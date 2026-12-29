# need-vector-index

[![CI](https://github.com/Hellblazer704/need-vector-index/actions/workflows/ci.yml/badge.svg)](https://github.com/Hellblazer704/need-vector-index/actions/workflows/ci.yml)

Do your embeddings need a vector index? Often a plain scan is fast enough, especially with filters,
and it has nothing to build, tune or keep in sync. This tool measures the options on **your**
vectors, queries and filters, on your machine, and names the cheapest one that meets your targets.

It compares exact float32, int8 and binary scans (no index) with HNSW (hnswlib, FAISS) and IVF
(FAISS), and it can check its own advice against a full-size run.

> Early version (0.1.0), checked on two real datasets (GloVe word vectors, up to 300,000 rows, and
> 38,000 text embeddings) and small synthetic ones. See [the results](#does-the-advice-hold-up) and [Limits](#limits).

## Install

You need Python 3.10+ and a C++17 compiler. From a clone of this repository:

```
pip install ".[faiss]"
```

Leave out `[faiss]` to skip the FAISS options. On Windows without Visual Studio, MinGW-w64 GCC works:
put it on `PATH` and set `CMAKE_GENERATOR=Ninja` and `CXX=g++` first.

## Use

```
need-vector-index check embeddings.npy queries.npy --recall 0.95 --p95-ms 10 --qps 200 --memory-mb 2000
```

The first line of the report is the answer: no, no but an index would be cheaper, yes, or nothing
tested fits. Below it are the pick, the conditions, and every option with the reason it failed.

With filters, give one metadata row per embedding and one JSON filter per query:

```
need-vector-index check embeddings.npy queries.npy --metadata items.csv --filters filters.jsonl
```

```json
{"lang": "en", "year": {">=": 2020}, "tag": ["news", "sport"]}
{}
```

Other useful options: `--total-rows` plans for more rows than you have, `--report` and `--json` save
the results, and `need-vector-index validate` runs every option at full size to test the advice.
Exit codes are 0 (done), 1 (nothing fits, or the advice failed validation) and 2 (bad input).

From Python:

```python
import numpy as np
from need_vector_index import Problem, Targets, recommend, recommendation_text

problem = Problem(np.load("embeddings.npy"), np.load("queries.npy"), k=10, metric="cosine")
result = recommend(problem, Targets(recall=0.95, p95_ms=10))
print(result.need_index, result.pick.name)
print(recommendation_text(result))
```

For a quick tour on made-up data, run `python examples/demo.py`.
[docs/design-walkthrough.md](docs/design-walkthrough.md) explains each part of the code.

## How it decides

1. **Sample.** Up to 20,000 rows are measured directly. Above that it uses a tenth of the data
   (20,000 to 200,000 rows) and measures at a quarter, a half and all of that sample.
2. **Drop what cannot fit.** Memory follows from the data layout, so options over the memory target
   are never built.
3. **Measure** recall against exact search, latency (one query at a time), throughput and build time.
4. **Predict the full size.**
   - Scan speed is timed on the sample repeated to full size (up to 256 MB, then scaled), because a
     small sample fits in the CPU cache and looks too fast.
   - HNSW latency, and build time for every index, follow a power law fitted to the three sample
     sizes.
   - IVF is sampled with as many lists as the full index will have. Its centroids are trained on one
     half of the sample and searched over the other, and it must still pass with half the probes.
   - Recall is assumed to fall as the data grows. For scans with rerank, k and the candidate budget
     are also shrunk to match the sample, and the lower of the two predictions is used.
5. **Pick the cheapest** option that clears the targets with a margin (one standard error on recall,
   10% on speed, or more if this machine's timings wander more). Within 5% on cost, the simpler
   option wins. If a scan misses by less than the known error, the answer is "too close to call".

**Cost** is CPU cores kept busy (query load plus rebuilds) plus memory. One core counts as 8 GB of
memory. That ratio is an assumption, not a price: set `--gb-per-core` from your provider's prices,
and `--load-qps` and `--rebuilds-per-day` from your workload. The answer can change with them.

The scans and hnswlib share the same distance kernels, picked at run time for the CPU: AVX-512
(VNNI/VPOPCNTDQ), AVX-512, AVX-VNNI, AVX2 or portable C++. FAISS uses its own.

## Does the advice hold up?

Each check recommends from a 10% sample, then measures all 29 settings at full size and compares.

### Real vectors

[GloVe](https://nlp.stanford.edu/projects/glove/) word vectors, 100 dimensions, cosine, recall@10,
300 held-out queries. The targets were committed before any full-size GloVe result was seen:

- **relaxed**: recall 0.95, p95 50 ms, 1 query/s of load
- **tight**: recall 0.90, p95 1 ms, 100 queries/s of load
- **throughput**: recall 0.90, 5,000 queries/s possible on 4 threads, 1,000 queries/s of load

| Rows | Case | Index needed? Said / truth | Pick from the sample | Pick at full size |
|---|---|---|---|---|
| 300,000 | relaxed | no / no | int8 scan | cheapest |
| 300,000 | tight | **yes / yes** | HNSW M=32, ef=128 | meets targets, costs 10% more than the best |
| 300,000 | throughput | **yes / yes** | HNSW M=32, ef=128 | meets targets, costs 3% more |
| 300,000, filters matching 1% | relaxed | no / no | int8 scan | cheapest |
| 300,000, filters matching 1% | tight | no / no | int8 scan | cheapest |
| 300,000, filters matching 1% | throughput | no / no | int8 scan | cheapest |
| 100,000 (browser open) | relaxed | no / no | int8 scan | cheapest |
| 100,000 (browser open) | tight | **yes / no (wrong)** | HNSW M=32, ef=128 | meets targets, costs 77% more |
| 100,000 (browser open) | throughput | no / no | HNSW M=32, ef=128 | meets targets, costs 93% more |

All nine picks met their targets, five were the cheapest option, and "is an index needed?" was right
eight times out of nine. The three cases in each group share one set of measurements, so this is
three independent runs, not nine.

- **The wrong answer.** At 100,000 rows the int8 scan was predicted at a p95 of 1.21 ms and measured
  at 0.80 ms, so it would have met the 1 ms target without an index.
- **The costly picks.** The cheapest option there, HNSW M=16 with ef=128, reached a recall of 0.906
  against a target of 0.90. Its prediction was too close to call, so the tool chose a safer one.
- **Filters change the answer.** With 1% filters the int8 scan took 0.09 ms (p95) at 300,000 rows,
  against 2.2 ms without them.
- **Predictions are rough.** Single p95 predictions ranged from 0.31 to 3.7 times the measured value.
  Recall was predicted at most 0.034 too high, but up to 0.32 too low (IVF with filters).

**Changed since these runs.** The costly picks came from predicting HNSW recall too low (0.80 against
0.91 measured), because recall falls fast on small samples and then levels off. Much of the timing
error came from the laptop itself: the same scan averaged 0.46 to 0.80 ms depending on which cores
Windows used. The tool now predicts HNSW recall differently, measures that timing spread, and can
answer "too close to call". The next section repeats the timing runs with these changes.

### Repeat with the changes (commit 2a8795e)

Same targets and laptop, 10% samples. The text embeddings and the second GloVe set were not used to
develop the changes. "Truth" is what the full-size run showed.

| Data | Case | Index needed? Said / truth | Pick from the sample | Pick at full size |
|---|---|---|---|---|
| DBpedia text, 38,000 x 1,536 | relaxed | no / no | int8 scan | meets targets, costs 24% more than the best |
| | tight | too close / yes | none | HNSW would have met the targets |
| | throughput | too close / yes | none | HNSW would have met the targets |
| DBpedia text, real filters | relaxed | no / no | binary scan + float32 rerank | meets targets, costs 3.4 times the best |
| | tight | too close / yes | none | HNSW would have met the targets |
| | throughput | too close / no | none | a binary scan would have met the targets |
| GloVe, 100,000 unused rows | relaxed | no / no | int8 scan | cheapest |
| | tight | no / no | HNSW M=16, ef=256 | meets targets, costs 62% more |
| | throughput | too close / no | HNSW M=16, ef=256 | meets targets, costs 86% more |
| GloVe, 300,000 rows (used in development) | relaxed | no / no | int8 scan | cheapest |
| | tight | too close / yes | none | HNSW would have met the targets |
| | throughput | too close / yes | none | HNSW would have met the targets |

**The changes made the tool more careful, not better at finding the cheapest option.**

- It was never wrong about needing an index, but it only answered 5 times out of 12. The other 7 were
  "too close to call". It made six picks: all met their targets, and two were the cheapest.
- In 5 of those 7, no scan came near the targets. Only the indexes were in doubt, so "you need an index,
  but which one is unclear" would have been the useful answer.
- The timing spread measured during these runs was 14% to 76%. A wide spread makes more options too
  close to call.
- Scan speed was predicted well: p95 was 0.68 to 1.26 times the measured value. HNSW was not: 0.35 to
  2.2 times, leaving out the filtered run.
- HNSW recall on GloVe is now predicted up to 0.061 too high, where the old rule was mostly too low.

These runs had three browsers open, and the laptop was plugged in during the filtered run, so its index
timings are unreliable. Details are in
[benchmarks/results/laptop-2a8795e](benchmarks/results/laptop-2a8795e/README.md).

### Text embeddings: recall only

This checks the new recall predictions on data not used to develop them: 38,000 DBpedia articles
embedded with OpenAI's text-embedding-ada-002 (1,536 dimensions), 462 held-out queries, a 10% sample
and all 29 settings. The filtered run uses topic, year and length taken from the article text, and its
filters match 0.05% to 87% of the rows. Nothing was timed.

| Predicted minus measured recall | No filters | Filters |
|---|---|---|
| HNSW (15 settings) | -0.038 to +0.002 | -0.026 to +0.003 |
| IVF (4 settings) | -0.121 to -0.005 | -0.145 to -0.011 |
| Scans (10 settings) | -0.085 to +0.002 | -0.080 to 0.000 |

Recall was never predicted more than 0.003 too high. IVF and binary scans with little oversampling are
still predicted too low. The data is the first file of
[dbpedia-entities-openai-1M](https://huggingface.co/datasets/KShivendu/dbpedia-entities-openai-1M)
(MIT) and is not included here.

### Synthetic vectors, and a miss

An earlier version ran six checks on small synthetic clusters (20,000 x 128 and 30,000 x 64). Five
picks were the cheapest option. **One failed its target**: FAISS IVF with nprobe=2 was predicted at
0.988 recall and measured at 0.864, against a target of 0.95.

The sample's IVF index had fewer lists than the full one, so probing 2 of them covered a larger share
of the data. The first fix, using the full-size number of lists, did worse on test data: each centroid
then had so few sample rows that they were too easy to find. Training on one half of the sample and
searching the other half fixed that. Repeating the failed check now predicts 0.897 for that option
and rejects it, and the new pick (nprobe=8) was the cheapest. That repeat uses the same data as the
miss, so the GloVe runs above are the fairer test.

### Conditions of the first runs

Intel Core Ultra 5 225H, 14.9 GB RAM, Windows 11, balanced power plan on mains power, AVX-VNNI
kernels, GCC 16.1, Python 3.11.9, FAISS 1.16.1, 4 threads for throughput and builds. The 300,000-row
unfiltered run had the laptop to itself. A web browser was open during the 100,000-row run, the
repeated synthetic check and possibly part of the filtered run, so those timings are less certain.

Full reports are in [benchmarks/results](benchmarks/results). The scripts that made them are
`benchmarks/glove_validation.py` and `benchmarks/synthetic_validation.py`. GloVe is published under the
[Public Domain Dedication and License](https://opendatacommons.org/licenses/pddl/); I used the first
300,300 rows of the copy prepared by [ann-benchmarks](https://github.com/erikbern/ann-benchmarks). The
data is not included here.

## Limits

- Predictions come from a sample and can be wrong, most of all when an option sits close to a target.
  IVF recall is usually predicted too low, so a good IVF option can be passed over. Run `validate`
  before you depend on an answer.
- "Too close to call" comes up often, above all on a busy laptop or with a small sample.
- HNSW speed is the least reliable prediction. Speed and cost advice has been checked on one set of
  text embeddings, with 38,000 rows.
- Timings include the Python call, about the same for every option, and need a quiet machine.
  Each query's latency is the median of three passes, which hides rare spikes.
- FAISS takes one filter per call, so its throughput suffers when every query has its own filter.
- Vectors are held in memory. Disk-based indexes, product quantisation and GPUs are not covered.
- hnswlib memory includes an estimated 40 bytes per row for its label map.
- The AVX-512 kernels pass the same tests as the others on CI machines that have AVX-512, but their
  speed has not been measured: the development machine lacks it. On ARM, the portable kernels are used.

## Related work

I read the code of these before settling the design:

- [autofaiss](https://github.com/criteo/autofaiss) picks a FAISS index from size and memory rules,
  then tunes its search setting to a latency budget. The closest tool to this one.
- FAISS [`ParameterSpace`](https://github.com/facebookresearch/faiss/blob/main/faiss/AutoTune.h) and
  [`bench_fw`](https://github.com/facebookresearch/faiss/tree/main/benchs/bench_fw) explore settings
  and keep the best speed/accuracy trade-offs.
- [vecstore](https://docs.rs/vecstore)'s tuner estimates HNSW settings from formulas.

This tool differs in treating "no index" as a real candidate, measuring with your filters, weighing
memory and rebuilds in one cost, and testing its sample-based advice at full size.

It bundles unmodified [hnswlib](https://github.com/nmslib/hnswlib) 0.8.0 headers (Apache-2.0) and
optionally uses [FAISS](https://github.com/facebookresearch/faiss) (MIT). The AVX2 popcount uses the
nibble-lookup method published by Wojciech Muła.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md), and [SECURITY.md](SECURITY.md) for reporting vulnerabilities.
MIT licensed.
