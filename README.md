# need-vector-index

Do your embeddings need a vector index? Often a plain scan is fast enough, especially with filters,
and it has nothing to build, tune or keep in sync. This tool measures the options on **your**
vectors, queries and filters, on your machine, and names the cheapest one that meets your targets.

It compares exact float32, int8 and binary scans (no index) with HNSW (hnswlib, FAISS) and IVF
(FAISS), and it can check its own advice against a full-size run.

> Early version (0.1.0). It has been tested on small synthetic data only. See [Limits](#limits).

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

## How it decides

1. **Sample.** Up to 20,000 rows are measured directly. Above that it uses a tenth of the data
   (20,000 to 200,000 rows) and measures at a quarter, a half and all of that sample.
2. **Drop what cannot fit.** Memory follows from the data layout, so options over the memory target
   are never built.
3. **Measure** recall against exact search, latency (one query at a time), throughput and build time.
4. **Predict the full size.**
   - Scan speed is timed on the sample repeated to full size (up to 256 MB, then scaled), because a
     small sample fits in the CPU cache and looks too fast.
   - Index latency and build time follow a power law fitted to the three sample sizes.
   - Recall is assumed to fall as the data grows. For scans with rerank, k and the candidate budget
     are also shrunk to match the sample, and the lower of the two predictions is used.
5. **Pick the cheapest** option that clears the targets with a margin (one standard error on recall,
   10% on speed). Within 5% on cost, the simpler option wins.

**Cost** is CPU cores kept busy (query load plus rebuilds) plus memory. One core counts as 8 GB of
memory. That ratio is an assumption, not a price: set `--gb-per-core` from your provider's prices,
and `--load-qps` and `--rebuilds-per-day` from your workload. The answer can change with them.

The scans and hnswlib share the same distance kernels, picked at run time for the CPU: AVX-512
(VNNI/VPOPCNTDQ), AVX-512, AVX-VNNI, AVX2 or portable C++. FAISS uses its own.

## Does the advice hold up?

Six small runs so far. Each one recommended from a 10% sample, then measured all 29 settings at full
size. Five picks were the true cheapest option, and one failed its target.

| Rows x dims | Case | Pick from the sample | At full size |
|---|---|---|---|
| 20,000 x 128 | relaxed latency | int8 scan (no index) | cheapest |
| 20,000 x 128 | p95 0.25 ms, 50 queries/s | FAISS IVF, nprobe=8 | cheapest |
| 20,000 x 128 | 2,000 queries/s load | FAISS IVF, nprobe=8 | cheapest |
| 20,000 x 128 | filters matching 1% of rows | int8 scan (no index) | cheapest |
| 30,000 x 64 | relaxed latency | int8 scan (no index) | cheapest |
| 30,000 x 64 | p95 0.15 ms, 50 queries/s | FAISS IVF, nprobe=2 | **miss**: recall 0.864, target 0.95 |

"Is an index needed?" was answered correctly in all six: none of these cases needed one, though in
three an index was cheaper to run.

**The miss.** Recall was predicted at 0.988. The sample's IVF index has fewer lists than the full
one, so probing 2 of them covers a larger share of the data. The tool does not correct for this yet.

**Read these with care.**

- The data is synthetic clusters, not real embeddings, and the sizes are small. No case tested here
  actually needed an index.
- I changed how recall is predicted after seeing early runs on the 20,000-row data, so only the
  30,000-row runs used data the method had not been adjusted on.
- Speed predictions were rough: single p95 values ranged from 0.45 to 3.3 times the measured one.
- Conditions: Intel Core Ultra 5 225H, 14.9 GB RAM, Windows 11, AVX-VNNI kernels, GCC 16.1,
  Python 3.11.9, FAISS 1.16.1, recall@10 target 0.95, 200 queries. It was a laptop in normal use,
  not an isolated benchmark machine.

Full reports are in [benchmarks/results](benchmarks/results). Repeat them with
`python benchmarks/synthetic_validation.py`.

## Limits

- Predictions come from a sample and can be wrong. Recall for binary codes with little oversampling
  and latency for IVF are the least reliable. Run `validate` before you depend on an answer.
- Timings include the Python call, about the same for every option, and need a quiet machine.
  Each query's latency is the median of three passes, which hides rare spikes.
- FAISS takes one filter per call, so its throughput suffers when every query has its own filter.
- Vectors are held in memory. Disk-based indexes, product quantisation and GPUs are not covered.
- hnswlib memory includes an estimated 40 bytes per row for its label map.
- The AVX-512 kernels compile but have not been run yet: the development machine lacks AVX-512.
  On ARM, the portable kernels are used.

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

## Develop

```
pip install -e ".[test,faiss]"
pytest
ruff check . && ruff format --check .
```

MIT licensed.
