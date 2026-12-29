# need-vector-index

[![CI](https://github.com/Hellblazer704/need-vector-index/actions/workflows/ci.yml/badge.svg)](https://github.com/Hellblazer704/need-vector-index/actions/workflows/ci.yml)

Do your embeddings need a vector index? Often a plain scan is fast enough, especially with filters,
and it has nothing to build, tune or keep in sync. This tool measures the options on **your**
vectors, queries and filters, on your machine, and names the cheapest one that meets your targets.

It compares exact float32, int8 and binary scans (no index) with HNSW (hnswlib, FAISS) and IVF
(FAISS), and it can check its own advice against a full-size run.

**Example:** for 500,000 image vectors and a 1 ms limit it said yes, and named the HNSW setting that
turned out to be the cheapest. For 120,000 text embeddings with filters and the same limit it said no:
a scan over binary codes took 0.75 ms, where the HNSW graphs it tried were slower or missed the recall
target. Early version (0.1.0): see [the results](#does-the-advice-hold-up), misses included, and
[the limits](#limits).

```mermaid
flowchart LR
  A[Your vectors, queries, filters] --> B[Measure every option on growing samples]
  B --> C[Predict recall, speed and memory at full size]
  C --> D[Judge against your targets and a cost model]
  D --> E[Index needed? Cheapest option]
  E -. validate .-> F[Run every option at full size and compare]
```

The scans are C++17 with SIMD, the rest is Python and NumPy, joined by pybind11.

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
   - HNSW latency is distances computed times the cost of one. The count comes from the samples, the
     cost from random reads in memory of the full size, because a large graph falls out of the cache.
   - Build time follows a power law fitted to the three sample sizes.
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

Real data that was not used to develop the current version, with the targets fixed before the runs. Each has three cases: **relaxed** (p95 50 ms), **tight** (p95 1 ms, 100 queries/s) and
**throughput** (5,000 queries/s).

| Data | Case | Index needed? Said / truth | Pick from the sample | Pick at full size |
|---|---|---|---|---|
| SIFT images, 500,000 x 128 | relaxed | no / no | int8 scan | cheapest |
| | tight | **yes / yes** | FAISS HNSW M=16, ef=32 | cheapest |
| | throughput | **yes / yes** | FAISS HNSW M=16, ef=32 | cheapest |
| Wikipedia text, 120,000 x 768 | relaxed | no / no | binary scan + int8 rerank | cheapest |
| | tight | no / no | HNSW M=16, ef=32 (cheaper than a scan) | cheapest |
| | throughput | no / no | HNSW M=16, ef=32 (cheaper than a scan) | cheapest |
| Wikipedia text, real filters | relaxed | no / no | int8 scan | costs 4% more than the best |
| | tight | no / no | binary scan + int8 rerank | costs 13% more |
| | throughput | no / no | binary scan + int8 rerank | costs 19% more |
| DBpedia text, 38,000 x 1,536 | relaxed | no / no | int8 scan | **misses**: recall 0.948, target 0.95 |
| | tight | no / no | binary scan + int8 rerank | costs 22% more |
| | throughput | no / no | binary scan + float32 rerank | costs 32% more |
| DBpedia text, real filters | relaxed | no / no | int8 scan | **misses**: recall 0.945, target 0.95 |
| | tight | no / no | binary scan + int8 rerank | costs 26% more |
| | throughput | no / no | binary scan + float32 rerank | costs 15% more |

- **"Do you need an index?" was right 15 times out of 15.** Always answering "no" would score 13 on
  the same cases, so the two real "yes" cases are what this rests on. An earlier version got one of
  nine wrong.
- **13 of 15 picks met their targets, and six were the cheapest option.** The two misses fell short on
  recall by 0.002 and 0.005. A target close to what an option can just reach is where to be careful.
- **HNSW speed without filters** was predicted at 0.71 to 1.23 times the measured p95 (45 settings).
  Scans were at 0.48 to 1.30 times.
  A later check on two other data sets gave a wider range: 0.61 to 1.43 for HNSW (30 settings) and 0.72
  to 1.83 for scans. HNSW was predicted too fast on 784-dimensional images at high `ef`.
- **HNSW speed with filters is still rough**: 0.60 to 6 times, mostly too slow. The later check had
  0.45 to 1.57, so it can also be predicted much too fast.
- The three cases of a group share one set of measurements: these are five independent runs, not 15.

Measured on a cloud virtual machine: 4 virtual cores of an Intel Xeon, 15 GB RAM, Linux, AVX-512 VNNI
kernels, GCC 13.3, Python 3.13, FAISS 1.16.1, 4 threads, nothing else running. Full reports are in
[benchmarks/results/linux-d83ae99](benchmarks/results/linux-d83ae99).

**A separate check by this project's own review**, on Fashion-MNIST and NYTimes vectors, gave 13 right,
one undecided and one wrong out of 15 (always "no" scores 12). All 12 picks met their targets and seven
were the cheapest. The wrong answer was "you need an index" where nothing tested met the targets, so
the report now says when an index may not be enough either.
[Details](benchmarks/README.md#a-separate-check-on-two-more-data-sets).

**It took several versions to get here, and the failures are published too.**
[benchmarks/README.md](benchmarks/README.md) has every earlier run, on this machine and on a Windows
laptop. [The article](docs/article.md) explains what a small sample gets wrong and how each miss was
fixed. The final version has not been re-timed on Windows.

## Limits

- Predictions come from a sample and can be wrong, most of all when an option sits close to a target.
  If 0.95 recall is a hard floor, ask for a little more. Run `validate` before you depend on an answer.
- IVF recall is usually predicted too low, so a good IVF option can be passed over.
- With selective filters, HNSW speed can be predicted several times too slow, or up to about twice too
  fast.
- `validate` can be slow with selective filters, because it runs every option at full size. With
  290,000 rows and filters matching down to 0.2%, it had not finished after 17 minutes on 4 cores.
- "Too close to call" comes up more on a busy laptop or with a small sample.
- The largest run so far has 500,000 rows. The memory probe stops at 256 MB, so for larger data HNSW
  may be slower than predicted.
- Timings include the Python call, about the same for every option, and need a quiet machine.
  Each query's latency is the median of three passes, which hides rare spikes.
- FAISS takes one filter per call, so its throughput suffers when every query has its own filter.
- Vectors are held in memory. Disk-based indexes, product quantisation and GPUs are not covered.
- hnswlib memory includes an estimated 40 bytes per row for its label map.
- On ARM, the portable kernels are used.

## Next

Product quantisation and on-disk indexes, for data that does not fit in memory. ARM kernels. Prediction
margins learned from past `validate` runs instead of fixed by hand.

## Tests

```
pip install ".[faiss,test]"
pytest
```

The tests compare every SIMD kernel with portable C++, check recall and filters against brute force, and
cover the predictions and decisions without timing anything. CI runs them on Linux and Windows.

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
