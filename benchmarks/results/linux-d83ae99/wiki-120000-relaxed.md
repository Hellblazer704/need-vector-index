# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: binary scan + int8 rerank, oversample=64
  - predicted: recall 0.953, p95 1.14 ms, 3,708 queries/s, 104 MB, build 0.972 s
  - measured: recall 0.964, p95 1.17 ms, 3,096 queries/s, 104 MB, build 0.949 s
- True best: binary scan + int8 rerank, oversample=64
  - measured: recall 0.964, p95 1.17 ms, 3,096 queries/s, 104 MB, build 0.949 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 120,000 rows x 768 dimensions, ip (predicted from samples of 3,000, 6,000, 12,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 7% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=64 | no | 0.964 | 1.17 | 3,096 | 104 | 0.949 | 0.01416 | yes |
| int8 scan | no | 0.966 | 7.76 | 491 | 92.6 | 0.52 | 0.01902 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.966 | 0.796 | 5,053 | 380 | 0.448 | 0.04828 | yes |
| binary scan + float32 rerank, oversample=64 | no | 0.996 | 1.21 | 3,050 | 380 | 0.448 | 0.04869 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.965 | 0.282 | 15,914 | 386 | 33.8 | 0.04986 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.989 | 0.462 | 8,061 | 386 | 33.8 | 0.05002 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.996 | 0.908 | 4,354 | 386 | 33.8 | 0.05039 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.969 | 0.275 | 18,533 | 392 | 29.2 | 0.05059 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.987 | 0.486 | 7,681 | 392 | 29.2 | 0.05077 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.983 | 4.11 | 668 | 374 | 9.65 | 0.05087 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.999 | 1.49 | 2,422 | 386 | 33.8 | 0.05088 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.995 | 0.84 | 3,897 | 392 | 29.2 | 0.05106 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.998 | 1.54 | 2,515 | 392 | 29.2 | 0.05162 | yes |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 2.79 | 1,094 | 386 | 33.8 | 0.05193 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 2.84 | 1,151 | 392 | 29.2 | 0.05264 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.980 | 0.433 | 13,071 | 408 | 42.5 | 0.05324 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.993 | 0.725 | 7,217 | 408 | 42.5 | 0.05348 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 1.3 | 3,652 | 408 | 42.5 | 0.05393 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 2.43 | 1,592 | 408 | 42.5 | 0.05475 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 4.15 | 997 | 408 | 42.5 | 0.05607 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 7.46 | 391 | 461 | 0.506 | 0.06481 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 7.87 | 350 | 461 | 0.506 | 0.06522 | yes |
| exact float32 scan | no | 1.000 | 34.3 | 131 | 369 | 2.95e-05 | 0.07935 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.856 | 0.673 | 5,194 | 104 | 0.949 | 0.01369 | no: recall 0.856 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.943 | 0.791 | 3,417 | 104 | 0.949 | 0.01379 | no: recall 0.943 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.655 | 0.255 | 15,367 | 374 | 9.65 | 0.04738 | no: recall 0.655 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.855 | 0.484 | 7,276 | 374 | 9.65 | 0.04758 | no: recall 0.855 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.865 | 0.814 | 5,547 | 380 | 0.448 | 0.0482 | no: recall 0.865 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.949 | 1.23 | 2,460 | 374 | 9.65 | 0.04824 | no: recall 0.949 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 31.9 | 34.3 |
| int8 scan | 0.957 | 0.966 | 6.84 | 7.76 |
| int8 scan + float32 rerank, oversample=2 | 0.998 | 1.000 | 8.5 | 7.87 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 9.09 | 7.46 |
| binary scan + int8 rerank, oversample=4 | 0.804 | 0.856 | 0.701 | 0.673 |
| binary scan + int8 rerank, oversample=16 | 0.921 | 0.943 | 0.789 | 0.791 |
| binary scan + int8 rerank, oversample=64 | 0.953 | 0.964 | 1.14 | 1.17 |
| binary scan + float32 rerank, oversample=4 | 0.815 | 0.865 | 0.722 | 0.814 |
| binary scan + float32 rerank, oversample=16 | 0.946 | 0.966 | 0.862 | 0.796 |
| binary scan + float32 rerank, oversample=64 | 0.985 | 0.996 | 1.44 | 1.21 |
| hnswlib HNSW M=16, ef=32 | 0.956 | 0.969 | 0.223 | 0.275 |
| hnswlib HNSW M=16, ef=64 | 0.983 | 0.987 | 0.386 | 0.486 |
| hnswlib HNSW M=16, ef=128 | 0.994 | 0.995 | 0.673 | 0.84 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.998 | 1.38 | 1.54 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.999 | 2.55 | 2.84 |
| hnswlib HNSW M=32, ef=32 | 0.977 | 0.980 | 0.401 | 0.433 |
| hnswlib HNSW M=32, ef=64 | 0.996 | 0.993 | 0.687 | 0.725 |
| hnswlib HNSW M=32, ef=128 | 0.996 | 0.998 | 1.18 | 1.3 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 2.09 | 2.43 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 3.56 | 4.15 |
| FAISS HNSW M=16, ef=32 | 0.967 | 0.965 | 0.272 | 0.282 |
| FAISS HNSW M=16, ef=64 | 0.992 | 0.989 | 0.472 | 0.462 |
| FAISS HNSW M=16, ef=128 | 0.993 | 0.996 | 0.811 | 0.908 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.999 | 1.51 | 1.49 |
| FAISS HNSW M=16, ef=512 | 1.000 | 1.000 | 2.78 | 2.79 |
| FAISS IVF-Flat, nprobe=2 | 0.517 | 0.655 | 0.395 | 0.255 |
| FAISS IVF-Flat, nprobe=8 | 0.760 | 0.855 | 0.803 | 0.484 |
| FAISS IVF-Flat, nprobe=32 | 0.897 | 0.949 | 2.23 | 1.23 |
| FAISS IVF-Flat, nprobe=128 | 0.970 | 0.983 | 7.34 | 4.11 |
