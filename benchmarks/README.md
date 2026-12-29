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

Truth was "no" in most cases. Always answering "no" would have scored 7 of 9, 7 of 12, 10 of 12, 13 of 15
and 13 of 15.

The scripts `*_validation.py` state where to get each data set. The rest of this page is the
write-up of the first two rows, as it stood then.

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

