# Design walkthrough

How each major part works, why it is built that way, and what someone might ask about it. File names
are links to the code.

## The one-minute version

You give the tool vectors, queries, optional filters and targets. It measures plain scans and vector
indexes on a sample, predicts how each would behave at full size, and picks the cheapest one that
meets the targets. If a plain scan is enough, the answer is "no, you do not need an index". A second
command, `validate`, runs everything at full size and reports how good the advice was.

The path of a run:

```
files -> data.py -> Problem -> forecast() -> Forecast -> judge() -> Recommendation -> report.py
                               (measures)               (targets, cost)
```

Measuring and judging are separate because measurements do not depend on the targets. One run can
answer many "what if the limit were 5 ms?" questions.

## 1. Distance kernels: [cpp/kernels_*.cpp](../cpp)

**What.** Four operations: float32 dot product, float32 squared distance, int8 dot product, and
Hamming distance on bits. Each exists in portable C++ and in versions for AVX2, AVX-VNNI, AVX-512 and
AVX-512 VNNI/VPOPCNTDQ.

**How the version is chosen.** [dispatch.cpp](../cpp/dispatch.cpp) asks the CPU which instructions it
has (CPUID) and asks the operating system whether it saves the wide registers (XGETBV). Both must say
yes. The choice happens at run time, so one build works on every x86-64 machine.

**Why kernels take a block of rows.** The chosen kernel is called through a pointer. For a 16-byte
binary code, a call per row would cost more than the distance. A block of 256 rows pays for one call.

**The int8 trick.** The VNNI instruction multiplies unsigned by signed bytes, but both of our inputs
are signed. The code passes `|q|` and moves the sign of `q` onto the other operand. That fails for
-128, whose absolute value does not fit in a signed byte, so quantisation stops at -127.

**Likely questions**

- *Why is each instruction set in its own file?* Each file is compiled with different flags. If such
  a file used a standard library template, the linker could keep its AVX copy for the whole program,
  which would crash on older CPUs. So those files include only the intrinsics header.
- *How do you know the SIMD code is right?* Tests compare every version with the portable one for
  each length from 1 to 69 and around larger register boundaries, plus overflow extremes. Integer
  results must be identical. Float results may differ by rounding, because the sums run in another order.
- *Why the extra assembler flag with GCC on Windows?* It is a precaution. GCC has a known bug there: it
  does not keep 32-byte stack alignment, so aligned AVX moves can crash. The flag makes the assembler
  emit unaligned moves.

## 2. Scans: [cpp/scan.cpp](../cpp/scan.cpp)

**What.** Look at every allowed row, keep the best k in a heap. Three ways to store a row:

| Form | Bytes per row (d dimensions) | Notes |
|---|---|---|
| float32 | 4d | exact |
| int8 | d + 4 (d + 8 for l2) | one scale per row, so one outlier row does not hurt the others |
| binary | d / 8 | sign of (value - mean), compared by Hamming distance |

int8 and binary can **rerank**: keep k x oversample candidates, then sort those by a better form.

**Filters.** A scan walks only the matching rows, so a filter that keeps 1% of rows makes it about
100 times cheaper. A graph index still has to walk the graph and discard what does not match. This is
the main reason a filtered workload may not need an index.

**Likely questions**

- *Is an int8 scan "exact"?* No. It looks at every row, but with rounded values, so recall is measured
  like any other option's.
- *Why subtract the mean before taking signs?* If a dimension is almost always positive, its sign says
  nothing. Centring makes each bit split the data.

## 3. Index adapters: [cpp/hnsw.cpp](../cpp/hnsw.cpp), [options.py](../src/need_vector_index/options.py)

**hnswlib** is header-only and normally picks its SIMD code when it is compiled. The adapter hands it
our kernels instead. Now the graph and the scans compute distances the same way, and a comparison
measures the algorithms, not the compilers.

**FAISS** comes from its Python package and is optional. It takes one filter per call, so queries that
share a filter are grouped.

**Memory** is computed from each structure's layout, not measured from the process. That makes it
available before building, so options over the memory target are skipped. A test compares the formulas
with the size of real built structures.

## 4. Measuring: [measure.py](../src/need_vector_index/measure.py)

- **Recall** counts a result as correct if it is as close as the true k-th neighbour. Comparing row
  numbers would punish an option for returning an equally good duplicate.
- **Latency** is one query per call on one thread. Each query keeps its median of three passes.
- **Throughput** uses several threads for at least 0.2 seconds.
- **Timing noise** is measured by repeating one fixed scan. The development laptop has three kinds of
  core. The same scan took about 0.39, 0.49 and 1.86 ms on them, and 0.46 to 0.80 ms on average when
  Windows chose. No prediction can be better than that, so the tool measures the spread and uses it.

## 5. Predicting full size: [recommend.py](../src/need_vector_index/recommend.py)

This is the hard part, because a small sample flatters almost everything.

| Quantity | What a sample gets wrong | What the tool does |
|---|---|---|
| Scan speed | the data fits in cache | repeats the sample's rows up to full size and times that: a scan does the same work whatever the values |
| Rerank recall | the candidates cover too much of a small sample | shrinks k and the candidate count with the sample, and brackets the answer |
| IVF recall | fewer lists, so each probe covers more | uses the full-size list count, trains on one half, searches the other |
| HNSW recall | falls fast at first, then levels off | uses half the latest rate, and keeps a range |
| HNSW speed | the graph fits in cache, and visits hide in a tiny graph | counts distances, and measures what one costs in memory of the full size |

**Likely question:** *Why is shrinking k right?* In a random tenth of the data, a row that ranks 40th
overall ranks about 4th. So "is the 10th neighbour among the best 160 candidates?" at full size
becomes "is the 1st among the best 16?" in the sample.

**How HNSW speed is predicted.** Time = distances computed x cost of one distance. On 300,000 GloVe
rows the two behaved very differently from a 30,000-row sample: the count grew by about 10%, while
each distance took about twice as long, because the graph no longer fitted in the CPU cache. A
timing on the sample mixes the two and shows neither. So the tool counts distances
(`count_distances`), and `random_read_ns` in [hnsw.cpp](../cpp/hnsw.cpp) measures random reads in
memory of the sample's size and of the full size. The difference is added to the cost per distance.

**Likely questions**

- *Why does the probe use malloc and not a NumPy array?* NumPy asks Linux for huge pages for large
  arrays and hnswlib does not. Huge pages make jumping around cheaper, so a probe in a NumPy array
  understated the cost, and by a different amount each time.
- *Why are selective filters handled query by query?* hnswlib keeps walking until it has found enough
  allowed rows. In a sample, a filter that allows 0.1% of rows can force it to visit nearly
  everything, and in the full data there is more to visit. Those few queries make up the p95.

## 6. Deciding: `judge`, `cheapest` and `decide` in [recommend.py](../src/need_vector_index/recommend.py)

**Cost** = CPU cores kept busy + memory / 8 GB. Busy cores are the query load times CPU time per query,
plus rebuilds. The 8 GB per core is an assumption that the user can change. It turns "faster but
bigger" into one number.

**Three answers per option.** An option clearly passes, clearly fails, or is within the known error.
If no scan clearly passes but one is within the error, the answer is **too close to call**. Without
that, the tool once said "yes, you need an index" when a scan predicted at 1.21 ms really took 0.80 ms
against a limit of 1 ms. If every scan clearly fails but some index comes close, the answer is "yes",
even when no single index can be named: an earlier version said "too close" there, which hid the
useful half of the answer.

**Ties.** Within 5% on cost, the simpler option wins, because an index brings work the cost misses:
builds, tuning and keeping it in sync.

## 7. Checking the advice: [validate.py](../src/need_vector_index/validate.py)

It recommends from a sample, runs every option on all rows, and reports the **regret**: how much more
the pick costs than the true best. The true best is the plain minimum, so the tool's own preference
for simplicity counts against it.

## What I would do next

- Learn the size of the prediction error from past `validate` runs, not from rules of thumb.
- Add product quantisation and on-disk indexes, which matter once vectors no longer fit in memory.
