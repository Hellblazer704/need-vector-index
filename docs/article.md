# A tenth of your data will lie to you about vector search

I wanted a tool that answers one question: do these embeddings need a vector index, or is a plain scan
enough? The obvious way is to take a tenth of the data, try every option on it, and scale the numbers
up. It does not work, because a small sample is
wrong about almost everything, and always in the flattering direction.

This is what the sample got wrong, what I measured, and what still fails. Every number comes from runs
in [benchmarks](../benchmarks/README.md), with the machine and the conditions next to it.

## Recall: the sample has fewer places to hide

The first miss was an IVF index. It was predicted to find 98.8% of the true neighbours and found 86.4%.

IVF splits the data into lists and searches a few of them. The number of lists grows with the data, so
an index built on the sample had fewer lists, and probing two of them covered a larger share of the
rows. The fix looks easy: give the sample as many lists as the full index will have. That did worse.
With only a few rows per list, a row that helped to place its list's centre sits almost on top of it,
and is far too easy to find.

What worked was to train the lists on one half of the sample and search the other half.

Scans that shortlist with binary codes and then rerank have the same problem in another form. A
shortlist of 160 is a big share of 4,000 rows and a tiny share of 40,000. A row that ranks 40th in the
full data ranks about 4th in a random tenth, so the shortlist has to shrink by the same factor. The
trouble is that "the best 10" then shrinks to "the best 1", and that one row stands in for the hardest
of the ten. Taken alone it is too pessimistic. On the text embeddings it put one option at 0.926 recall
that really reached 0.953. The tool now computes a pessimistic and an optimistic version and works with
the range.

## Speed: a distance is not a fixed price

The second miss was about speed. On 300,000 word vectors the tool picked an HNSW graph and promised
8,400 queries a second. It got 4,500.

My model fitted a curve to the timings at three sample sizes and extended it. To see what the curve was
missing, I counted distance computations as well as time (FAISS HNSW, M=16, ef=128):

| Rows | Time per query | Distances per query | Time per distance |
|---:|---:|---:|---:|
| 7,500 | 0.087 ms | 2,225 | 39 ns |
| 15,000 | 0.102 ms | 2,420 | 42 ns |
| 30,000 | 0.115 ms | 2,539 | 45 ns |
| 100,000 | 0.188 ms | 2,643 | 71 ns |
| 300,000 | 0.284 ms | 2,716 | 105 ns |

From 30,000 to 300,000 rows the graph does only 7% more work. Each unit of work costs 2.3 times as
much. HNSW jumps around in memory, and once the graph no longer fits in the CPU cache, every jump waits.
The three samples all fitted in the cache, so no curve through them could have shown it.

So the tool now predicts the two parts separately. It counts distances on the sample, where the count
is nearly settled. Then it allocates memory of the full size, reads vectors from it at random, and
measures what a read costs there.

The first version of that probe gave a different answer each time I ran it: 33 ns, then 62 ns, for the
same size. The probe used a NumPy array, and NumPy asks Linux for huge pages when an array is large.
hnswlib uses plain `malloc`, which on that machine gets ordinary 4 KB pages. Huge pages make random
reads cheaper, so I was timing memory that the index would never have. Allocating the probe the way
hnswlib does made it repeatable.

## Filters: the slow queries are a different kind of query

With a filter on each query, the predicted p95 for hnswlib was as low as 0.15 of the measured one.

hnswlib keeps walking its graph until it has found enough rows that pass the filter. If the filter
allows one row in a thousand, that can mean most of the graph. In a sample it hits the end of the graph
and stops; in the full data there is ten times more graph to walk. Meanwhile the average query, with a
mild filter, hardly changes. Averages hid this completely. Extending each query by itself brought it
out.

A plain scan has the opposite behaviour: it only looks at the rows that pass, so a selective filter
makes it faster. That is why a filtered workload is often the one that does not need an index.

## "I don't know" has to say what it doesn't know

An early version told me an index was needed when a scan really took 0.80 ms against a limit of 1 ms. It
had predicted 1.21 ms, on a laptop where the same scan takes 0.39 to 1.86 ms depending on which core
Windows puts it on. No model fixes that, so I let the tool say "too close to call".

Then it said so 7 times out of 12. In 5 of those, every plain scan was far too slow, and the only open
question was which index to use. "You need an index, but I can't tell you which" is a useful answer.
"Too close to call" threw it away.

## Does it work now?

I ran the last version on data I had not used to build it: SIFT image descriptors, Wikipedia passages and
another slice of DBpedia, the two text sets with and without filters. That makes 15 cases from five
independent runs.

- It was right about needing an index 15 times out of 15. "No" was the truth in 13 of them, so a tool
  that always says no would score 13.
- 13 of its 15 picks met their targets. Both misses were an int8 scan that reached 0.948 and 0.945 recall
  against a target of 0.95.
- Six picks were the cheapest option, and the other seven cost 4% to 32% more than the best.
- Without filters, HNSW's p95 was predicted at 0.71 to 1.23 times the measured value. Before the change
  it was 0.38 to 1.46 on the same machine, with other data.
- A later check on two more data sets was less kind: 13 right, one undecided and one wrong out of 15, and
  HNSW predictions of 0.61 to 1.43 times the measured value. All 12 picks met their targets.
- With filters, HNSW predictions are still poor. They err mostly on the slow side here, but the
  later check had some at under half the measured time.

The result I did not expect is how far scans go. On 38,000 text embeddings of 1,536 dimensions, a scan over
one bit per dimension, reranked with int8, answered in under 0.6 ms at the 95th percentile with a recall
above 0.9. It needed 66 MB, where the HNSW graphs needed about 240 MB. The same trick fails on
SIFT, where one bit per dimension keeps too little: recall was 0.30 to 0.72. That is the case for
measuring your own data.

Filters made the gap wider. On 120,000 Wikipedia passages with filters, that scan took 0.75 ms. hnswlib
took 43 ms at its fastest setting, because it kept walking to find rows that passed. FAISS stops early
instead, and found only 69% of the right rows in 0.3 ms.

## What I would tell someone doing this

- Measure what your sample cannot show. Mine could not show cache misses, list sizes or the end of the
  graph.
- Split a timing into a count and a cost before extending it. They scale for different reasons.
- Test advice on data you did not use to build it, and keep the misses. Each fix above came from one.
