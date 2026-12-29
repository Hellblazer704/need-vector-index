# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.979, p95 2.27 ms, 1,583 queries/s, 31.2 MB, build 0.112 s
  - measured: recall 0.983, p95 2.07 ms, 1,645 queries/s, 31.2 MB, build 0.112 s
- True best: int8 scan
  - measured: recall 0.983, p95 2.07 ms, 1,645 queries/s, 31.2 MB, build 0.112 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 300,000 rows x 100 dimensions, cosine (predicted from samples of 7,500, 15,000, 30,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 63% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.983 | 2.07 | 1,645 | 31.2 | 0.112 | 0.005672 | yes |
| exact float32 scan | no | 1.000 | 6.12 | 569 | 120 | 6.06e-05 | 0.02048 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 2.15 | 1,547 | 151 | 0.124 | 0.02073 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 2.22 | 1,463 | 151 | 0.124 | 0.02077 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.955 | 1.51 | 2,711 | 163 | 39.2 | 0.02342 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.960 | 1.48 | 3,165 | 179 | 32.7 | 0.0249 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.964 | 0.783 | 4,203 | 217 | 68.6 | 0.03079 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.989 | 2.21 | 1,766 | 217 | 68.6 | 0.03159 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.306 | 0.665 | 7,118 | 36 | 0.25 | 0.00501 | no: recall 0.306 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.472 | 0.671 | 6,259 | 36 | 0.25 | 0.00507 | no: recall 0.472 is below 0.95 |
| binary scan + int8 rerank, oversample=64 | no | 0.642 | 0.909 | 4,430 | 36 | 0.25 | 0.005316 | no: recall 0.642 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.454 | 0.0607 | 67,198 | 123 | 6.58 | 0.01597 | no: recall 0.454 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.667 | 0.117 | 43,940 | 123 | 6.58 | 0.01601 | no: recall 0.667 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.306 | 0.624 | 6,991 | 125 | 0.133 | 0.01609 | no: recall 0.306 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.831 | 0.235 | 16,381 | 123 | 6.58 | 0.01611 | no: recall 0.831 is below 0.95 |
| binary scan + float32 rerank, oversample=16 | no | 0.472 | 0.641 | 5,698 | 125 | 0.133 | 0.01616 | no: recall 0.472 is below 0.95 |
| binary scan + float32 rerank, oversample=64 | no | 0.643 | 0.984 | 4,386 | 125 | 0.133 | 0.01642 | no: recall 0.643 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.939 | 0.733 | 4,760 | 123 | 6.58 | 0.01655 | no: recall 0.939 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.717 | 0.165 | 31,391 | 163 | 39.2 | 0.02229 | no: recall 0.717 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.798 | 0.238 | 19,369 | 163 | 39.2 | 0.02235 | no: recall 0.798 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.875 | 0.38 | 11,106 | 163 | 39.2 | 0.02248 | no: recall 0.875 is below 0.95 |
| FAISS HNSW M=16, ef=256 | yes | 0.924 | 0.754 | 5,712 | 163 | 39.2 | 0.02277 | no: recall 0.924 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.720 | 0.0998 | 38,576 | 179 | 32.7 | 0.02393 | no: recall 0.720 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.806 | 0.153 | 23,464 | 179 | 32.7 | 0.02398 | no: recall 0.806 is below 0.95 |
| hnswlib HNSW M=16, ef=128 | yes | 0.870 | 0.287 | 13,910 | 179 | 32.7 | 0.02407 | no: recall 0.870 is below 0.95 |
| hnswlib HNSW M=16, ef=256 | yes | 0.928 | 0.503 | 5,904 | 179 | 32.7 | 0.02424 | no: recall 0.928 is below 0.95 |
| hnswlib HNSW M=32, ef=32 | yes | 0.793 | 0.151 | 26,159 | 217 | 68.6 | 0.03029 | no: recall 0.793 is below 0.95 |
| hnswlib HNSW M=32, ef=64 | yes | 0.861 | 0.237 | 15,578 | 217 | 68.6 | 0.03036 | no: recall 0.861 is below 0.95 |
| hnswlib HNSW M=32, ef=128 | yes | 0.920 | 0.431 | 6,259 | 217 | 68.6 | 0.0305 | no: recall 0.920 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 6.08 | 6.12 |
| int8 scan | 0.979 | 0.983 | 2.27 | 2.07 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 2.37 | 2.15 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 2.15 | 2.22 |
| binary scan + int8 rerank, oversample=4 | 0.267 | 0.306 | 0.541 | 0.665 |
| binary scan + int8 rerank, oversample=16 | 0.435 | 0.472 | 0.574 | 0.671 |
| binary scan + int8 rerank, oversample=64 | 0.538 | 0.642 | 0.893 | 0.909 |
| binary scan + float32 rerank, oversample=4 | 0.267 | 0.306 | 0.75 | 0.624 |
| binary scan + float32 rerank, oversample=16 | 0.435 | 0.472 | 0.682 | 0.641 |
| binary scan + float32 rerank, oversample=64 | 0.539 | 0.643 | 1.12 | 0.984 |
| hnswlib HNSW M=16, ef=32 | 0.757 | 0.720 | 0.11 | 0.0998 |
| hnswlib HNSW M=16, ef=64 | 0.832 | 0.806 | 0.0838 | 0.153 |
| hnswlib HNSW M=16, ef=128 | 0.892 | 0.870 | 0.445 | 0.287 |
| hnswlib HNSW M=16, ef=256 | 0.960 | 0.928 | 0.834 | 0.503 |
| hnswlib HNSW M=16, ef=512 | 0.987 | 0.960 | 1.77 | 1.48 |
| hnswlib HNSW M=32, ef=32 | 0.804 | 0.793 | 0.236 | 0.151 |
| hnswlib HNSW M=32, ef=64 | 0.885 | 0.861 | 0.381 | 0.237 |
| hnswlib HNSW M=32, ef=128 | 0.959 | 0.920 | 0.65 | 0.431 |
| hnswlib HNSW M=32, ef=256 | 0.989 | 0.964 | 1.61 | 0.783 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.989 | 2.34 | 2.21 |
| FAISS HNSW M=16, ef=32 | 0.778 | 0.717 | 0.188 | 0.165 |
| FAISS HNSW M=16, ef=64 | 0.816 | 0.798 | 0.268 | 0.238 |
| FAISS HNSW M=16, ef=128 | 0.902 | 0.875 | 0.624 | 0.38 |
| FAISS HNSW M=16, ef=256 | 0.954 | 0.924 | 0.894 | 0.754 |
| FAISS HNSW M=16, ef=512 | 0.996 | 0.955 | 3.37 | 1.51 |
| FAISS IVF-Flat, nprobe=2 | 0.328 | 0.454 | 0.0719 | 0.0607 |
| FAISS IVF-Flat, nprobe=8 | 0.582 | 0.667 | 0.122 | 0.117 |
| FAISS IVF-Flat, nprobe=32 | 0.778 | 0.831 | 0.323 | 0.235 |
| FAISS IVF-Flat, nprobe=128 | 0.920 | 0.939 | 1.01 | 0.733 |
