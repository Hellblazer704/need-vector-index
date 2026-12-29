# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: binary scan + int8 rerank, oversample=16
  - predicted: recall 0.926, p95 0.445 ms, 9,518 queries/s, 65.8 MB, build 0.666 s
  - measured: recall 0.953, p95 0.448 ms, 8,906 queries/s, 65.8 MB, build 0.665 s
- True best: binary scan + int8 rerank, oversample=4
  - measured: recall 0.940, p95 0.362 ms, 11,974 queries/s, 65.8 MB, build 0.665 s
- Extra cost of the pick: 20.6%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.9, p95 of at most 1 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 2% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 100 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=4 | no | 0.940 | 0.362 | 11,974 | 65.8 | 0.665 | 0.04154 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.953 | 0.448 | 8,906 | 65.8 | 0.665 | 0.05011 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.965 | 0.293 | 23,401 | 239 | 7.69 | 0.05261 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.950 | 0.317 | 18,414 | 241 | 6.86 | 0.0531 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.975 | 0.43 | 14,088 | 246 | 8.64 | 0.06213 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.975 | 0.354 | 12,356 | 241 | 0.279 | 0.06263 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.991 | 0.462 | 13,154 | 239 | 7.69 | 0.06643 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.984 | 0.501 | 11,228 | 241 | 6.86 | 0.06796 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 0.46 | 9,433 | 241 | 0.279 | 0.07317 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.953 | 0.771 | 5,511 | 65.8 | 0.665 | 0.0819 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.992 | 0.713 | 8,004 | 246 | 8.64 | 0.08356 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.997 | 0.809 | 7,248 | 239 | 7.69 | 0.09384 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.997 | 0.859 | 6,439 | 241 | 6.86 | 0.0956 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 0.936 | 0.873 | 8,185 | 239 | 1.89 | 0.1012 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.881 | 5,026 | 241 | 0.279 | 0.1126 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.597 | 0.225 | 69,360 | 239 | 1.89 | 0.04824 | no: recall 0.597 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.805 | 0.409 | 28,878 | 239 | 1.89 | 0.06369 | no: recall 0.805 is below 0.9 |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 1.22 | 4,743 | 246 | 8.64 | 0.1199 | no: p95 1.22 ms is over 1 ms |
| FAISS HNSW M=16, ef=256 | yes | 0.999 | 1.43 | 3,715 | 239 | 7.69 | 0.14 | no: p95 1.43 ms is over 1 ms |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 1.57 | 3,621 | 241 | 6.86 | 0.146 | no: p95 1.57 ms is over 1 ms |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 2.12 | 2,683 | 246 | 8.64 | 0.1868 | no: p95 2.12 ms is over 1 ms |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 2.68 | 2,046 | 241 | 6.86 | 0.2294 | no: p95 2.68 ms is over 1 ms |
| FAISS HNSW M=16, ef=512 | yes | 0.999 | 2.62 | 2,025 | 239 | 7.69 | 0.2297 | no: p95 2.62 ms is over 1 ms |
| int8 scan | no | 0.953 | 2.47 | 1,749 | 58.5 | 0.391 | 0.2446 | no: p95 2.47 ms is over 1 ms |
| FAISS IVF-Flat, nprobe=128 | yes | 0.994 | 2.55 | 2,206 | 239 | 1.89 | 0.2482 | no: p95 2.55 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 2.5 | 1,650 | 292 | 0.39 | 0.2762 | no: p95 2.5 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 2.5 | 1,687 | 292 | 0.39 | 0.2779 | no: p95 2.5 ms is over 1 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 3.65 | 1,651 | 246 | 8.64 | 0.2991 | no: p95 3.65 ms is over 1 ms |
| exact float32 scan | no | 1.000 | 15.5 | 244 | 233 | 3.3e-05 | 1.527 | no: p95 15.5 ms is over 1 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 14.7 | 15.5 |
| int8 scan | 0.955 | 0.953 | 2.31 | 2.47 |
| int8 scan + float32 rerank, oversample=2 | 0.989 | 1.000 | 2.25 | 2.5 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 2.12 | 2.5 |
| binary scan + int8 rerank, oversample=4 | 0.857 | 0.940 | 0.372 | 0.362 |
| binary scan + int8 rerank, oversample=16 | 0.926 | 0.953 | 0.445 | 0.448 |
| binary scan + int8 rerank, oversample=64 | 0.931 | 0.953 | 0.735 | 0.771 |
| binary scan + float32 rerank, oversample=4 | 0.890 | 0.975 | 0.367 | 0.354 |
| binary scan + float32 rerank, oversample=16 | 0.991 | 0.999 | 0.459 | 0.46 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.822 | 0.881 |
| hnswlib HNSW M=16, ef=32 | 0.932 | 0.950 | 0.201 | 0.317 |
| hnswlib HNSW M=16, ef=64 | 0.968 | 0.984 | 0.376 | 0.501 |
| hnswlib HNSW M=16, ef=128 | 0.998 | 0.997 | 0.69 | 0.859 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 1.39 | 1.57 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.999 | 2.65 | 2.68 |
| hnswlib HNSW M=32, ef=32 | 0.965 | 0.975 | 0.213 | 0.43 |
| hnswlib HNSW M=32, ef=64 | 0.990 | 0.992 | 0.323 | 0.713 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.998 | 0.67 | 1.22 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 1.3 | 2.12 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 2.55 | 3.65 |
| FAISS HNSW M=16, ef=32 | 0.926 | 0.965 | 0.198 | 0.293 |
| FAISS HNSW M=16, ef=64 | 0.980 | 0.991 | 0.42 | 0.462 |
| FAISS HNSW M=16, ef=128 | 0.996 | 0.997 | 0.701 | 0.809 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.999 | 1.39 | 1.43 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.999 | 2.76 | 2.62 |
| FAISS IVF-Flat, nprobe=2 | 0.475 | 0.597 | 0.303 | 0.225 |
| FAISS IVF-Flat, nprobe=8 | 0.782 | 0.805 | 0.411 | 0.409 |
| FAISS IVF-Flat, nprobe=32 | 0.932 | 0.936 | 1.12 | 0.873 |
| FAISS IVF-Flat, nprobe=128 | 0.988 | 0.994 | 3.41 | 2.55 |
