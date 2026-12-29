# Benchmarks

Every check recommends from a 10% sample, measures all 29 settings at full size and compares. The current
results are in the [main README](../README.md#does-the-advice-hold-up). This page keeps the earlier ones,
because each miss led to a change.

| Reports | Code | Machine | "Needed?" right | Picks that met targets | Cheapest | What it showed |
|---|---|---|---|---|---|---|
| [results](results) (glove-*) | first versions | laptop | 8 of 9 | 9 of 9 | 5 | a scan that would have fitted was ruled out |
| [laptop-2a8795e](results/laptop-2a8795e) | 2a8795e | laptop | 5 of 12, 7 undecided | 6 of 6 | 2 | "too close to call" hid clear answers |
| [linux-2a8795e](results/linux-2a8795e) | 2a8795e | cloud VM | 12 of 12 | 11 of 12 | 4 | HNSW twice as slow as promised at 300,000 rows |
| [linux-3086bf0](results/linux-3086bf0) | 3086bf0 | cloud VM | 15 of 15 | 12 of 14 | 8 | margins too thin for a predicted HNSW |
| [linux-d83ae99](results/linux-d83ae99) | d83ae99 | cloud VM | 15 of 15 | 13 of 15 | 6 | the current version |
| [review-fb6bd36](results/review-fb6bd36) | fb6bd36 | cloud VM | 13 of 15, 1 undecided | 12 of 12 | 7 | "you need an index" where nothing fitted |

Truth was "no" in most cases. Always answering "no" would have scored 7 of 9, 7 of 12, 10 of 12, 13 of 15,
13 of 15 and 12 of 15.

The scripts `*_validation.py` state where to get each data set. After the next section, the
rest of this page is the write-up of the first two rows, as it stood then.

## A separate check on two more data sets

This was run by the project's own review, not by an outside party, on commit fb6bd36. The predictions
have not changed since. It used 10% samples, 300 queries from each test set, and these data sets:

- [Fashion-MNIST](https://huggingface.co/datasets/open-vdb/fashion-mnist-784-euclidean), 60,000 x 784,
  l2, without filters and with five synthetic filters matching 50%, 30%, 10%, 2% and 0.2% of the rows
- [NYTimes](https://huggingface.co/datasets/open-vdb/nytimes-256-angular), 289,761 x 256, cosine, after
  removing all-zero rows

The cases were the usual three, plus recall 0.98 with a p95 of 3 ms, and recall 0.90 with a p95 of 10 ms
in half the memory of the raw vectors. That is three independent runs, not 15.

- **"Index needed?"** was right 13 times. Always answering "no" would score 12.
- **Wrong:** NYTimes at recall 0.98 and 3 ms. It said an index is needed, but nothing fitted at full size.
  The closest was hnswlib M=32 with ef=512, at 0.980 and 3.17 ms. The report used to say "Yes, you need a
  vector index" here. It now says that no plain scan will do and an index may not either.
- **Undecided:** Fashion-MNIST throughput. The truth was no, though an index is cheaper. The tentative
  pick met the targets and cost 14% more than the best.
- **NYTimes tight and throughput:** it rightly said an index is needed, but could not name one.
- **All 12 picks met their targets, and seven were the cheapest.** The other five were all unfiltered
  Fashion-MNIST. The relaxed pick cost 3.0 times the best, because int8 recall was predicted at 0.931 and
  measured at 0.959. The memory pick cost 2.6 times the best.
- **p95 predictions without filters** were 0.61 to 1.43 times the measured value for HNSW and 0.72 to 1.83
  times for scans. HNSW on Fashion-MNIST at ef=256 and 512 was at 0.61 to 0.78. With filters, HNSW was at
  0.45 to 1.57.
- **Not finished:** NYTimes with filters was stopped after about 17 minutes. `validate` is slow when
  filters match very few rows.

Machine: a cloud VM with 4 virtual cores of an Intel Xeon, 15 GB RAM, Linux, AVX-512 VNNI kernels, Python
3.13, FAISS 1.16.1, 4 threads. [summary.txt](results/review-fb6bd36/summary.txt) has every prediction next
to its measurement, and [openvdb_validation.py](openvdb_validation.py) repeats the runs.

## Real vectors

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

## Repeat with the changes (commit 2a8795e)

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
[benchmarks/results/laptop-2a8795e](results/laptop-2a8795e/README.md).

## Text embeddings: recall only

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

## Synthetic vectors, and a miss

An earlier version ran six checks on small synthetic clusters (20,000 x 128 and 30,000 x 64). Five
picks were the cheapest option. **One failed its target**: FAISS IVF with nprobe=2 was predicted at
0.988 recall and measured at 0.864, against a target of 0.95.

The sample's IVF index had fewer lists than the full one, so probing 2 of them covered a larger share
of the data. The first fix, using the full-size number of lists, did worse on test data: each centroid
then had so few sample rows that they were too easy to find. Training on one half of the sample and
searching the other half fixed that. Repeating the failed check now predicts 0.897 for that option
and rejects it, and the new pick (nprobe=8) was the cheapest. That repeat uses the same data as the
miss, so the GloVe runs above are the fairer test.

## Conditions of the first runs

Intel Core Ultra 5 225H, 14.9 GB RAM, Windows 11, balanced power plan on mains power, AVX-VNNI
kernels, GCC 16.1, Python 3.11.9, FAISS 1.16.1, 4 threads for throughput and builds. The 300,000-row
unfiltered run had the laptop to itself. A web browser was open during the 100,000-row run, the
repeated synthetic check and possibly part of the filtered run, so those timings are less certain.

Full reports are in [benchmarks/results](results). The scripts that made them are
`glove_validation.py` and `synthetic_validation.py`. GloVe is published under the
[Public Domain Dedication and License](https://opendatacommons.org/licenses/pddl/); I used the first
300,300 rows of the copy prepared by [ann-benchmarks](https://github.com/erikbern/ann-benchmarks). The
data is not included here.

