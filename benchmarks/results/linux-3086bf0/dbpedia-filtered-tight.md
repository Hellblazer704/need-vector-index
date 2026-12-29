# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: binary scan + int8 rerank, oversample=4
  - predicted: recall 0.918, p95 0.367 ms, 14,845 queries/s, 65.8 MB, build 0.678 s
  - measured: recall 0.945, p95 0.367 ms, 14,897 queries/s, 65.8 MB, build 0.677 s
- True best: binary scan + int8 rerank, oversample=4
  - measured: recall 0.945, p95 0.367 ms, 14,897 queries/s, 65.8 MB, build 0.677 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 347 filtered
- Targets: recall@10 of at least 0.9, p95 of at most 1 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 23% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 100 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=4 | no | 0.945 | 0.367 | 14,897 | 65.8 | 0.677 | 0.03381 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.956 | 0.449 | 11,754 | 65.8 | 0.677 | 0.04189 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.979 | 0.357 | 13,761 | 241 | 0.285 | 0.05509 | yes |
| binary scan + float32 rerank, oversample=16 | no | 1.000 | 0.456 | 10,501 | 241 | 0.285 | 0.065 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.956 | 0.784 | 5,847 | 65.8 | 0.677 | 0.07173 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.946 | 0.55 | 8,297 | 239 | 11.8 | 0.07551 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.978 | 0.874 | 5,243 | 239 | 11.8 | 0.1029 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.879 | 4,307 | 241 | 0.285 | 0.1033 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.330 | 0.251 | 23,131 | 239 | 3.42 | 0.05098 | no: recall 0.330 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.584 | 0.319 | 18,987 | 239 | 3.42 | 0.05584 | no: recall 0.584 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.883 | 0.377 | 12,178 | 239 | 11.8 | 0.05952 | no: recall 0.883 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.932 | 1.33 | 6,125 | 241 | 7.39 | 0.08464 | no: p95 1.33 ms is over 1 ms |
| FAISS IVF-Flat, nprobe=32 | yes | 0.776 | 0.821 | 5,300 | 239 | 3.42 | 0.08748 | no: recall 0.776 is below 0.9 |
| hnswlib HNSW M=32, ef=32 | yes | 0.970 | 1.81 | 5,512 | 246 | 8.08 | 0.1066 | no: p95 1.81 ms is over 1 ms |
| hnswlib HNSW M=16, ef=64 | yes | 0.967 | 2.58 | 3,407 | 241 | 7.39 | 0.123 | no: p95 2.58 ms is over 1 ms |
| hnswlib HNSW M=32, ef=64 | yes | 0.987 | 3.34 | 2,860 | 246 | 8.08 | 0.1524 | no: p95 3.34 ms is over 1 ms |
| FAISS HNSW M=16, ef=256 | yes | 0.992 | 1.51 | 3,350 | 239 | 11.8 | 0.1557 | no: p95 1.51 ms is over 1 ms |
| hnswlib HNSW M=16, ef=128 | yes | 0.988 | 4.89 | 2,781 | 241 | 7.39 | 0.1913 | no: p95 4.89 ms is over 1 ms |
| FAISS IVF-Flat, nprobe=128 | yes | 0.916 | 3.03 | 2,609 | 239 | 3.42 | 0.2229 | no: p95 3.03 ms is over 1 ms |
| hnswlib HNSW M=32, ef=128 | yes | 0.994 | 6.6 | 2,074 | 246 | 8.08 | 0.2507 | no: p95 6.6 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 4.63 | 2,718 | 292 | 0.396 | 0.321 | no: p95 4.63 ms is over 1 ms |
| FAISS HNSW M=16, ef=512 | yes | 0.995 | 3.33 | 1,495 | 239 | 11.8 | 0.3259 | no: p95 3.33 ms is over 1 ms |
| int8 scan | no | 0.956 | 4.99 | 1,965 | 58.5 | 0.399 | 0.3376 | no: p95 4.99 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 4.83 | 1,886 | 292 | 0.396 | 0.3471 | no: p95 4.83 ms is over 1 ms |
| hnswlib HNSW M=16, ef=256 | yes | 0.997 | 9.67 | 1,154 | 241 | 7.39 | 0.3482 | no: p95 9.67 ms is over 1 ms |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 11.1 | 893 | 246 | 8.08 | 0.4283 | no: p95 11.1 ms is over 1 ms |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 14.4 | 520 | 241 | 7.39 | 0.5889 | no: p95 14.4 ms is over 1 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 16.4 | 491 | 246 | 8.08 | 0.7392 | no: p95 16.4 ms is over 1 ms |
| exact float32 scan | no | 1.000 | 19 | 293 | 233 | 3.1e-05 | 1.155 | no: p95 19 ms is over 1 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 17.2 | 19 |
| int8 scan | 0.960 | 0.956 | 4.37 | 4.99 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 3.07 | 4.83 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 3.11 | 4.63 |
| binary scan + int8 rerank, oversample=4 | 0.918 | 0.945 | 0.367 | 0.367 |
| binary scan + int8 rerank, oversample=16 | 0.950 | 0.956 | 0.451 | 0.449 |
| binary scan + int8 rerank, oversample=64 | 0.953 | 0.956 | 0.765 | 0.784 |
| binary scan + float32 rerank, oversample=4 | 0.956 | 0.979 | 0.363 | 0.357 |
| binary scan + float32 rerank, oversample=16 | 0.996 | 1.000 | 0.465 | 0.456 |
| binary scan + float32 rerank, oversample=64 | 0.999 | 1.000 | 1.03 | 0.879 |
| hnswlib HNSW M=16, ef=32 | 0.963 | 0.932 | 3.94 | 1.33 |
| hnswlib HNSW M=16, ef=64 | 0.991 | 0.967 | 7.5 | 2.58 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 0.988 | 14 | 4.89 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.997 | 27.1 | 9.67 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.999 | 27.5 | 14.4 |
| hnswlib HNSW M=32, ef=32 | 0.965 | 0.970 | 4.61 | 1.81 |
| hnswlib HNSW M=32, ef=64 | 0.993 | 0.987 | 8.8 | 3.34 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.994 | 16.4 | 6.6 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 29 | 11.1 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 29.3 | 16.4 |
| FAISS HNSW M=16, ef=32 | 0.920 | 0.883 | 0.495 | 0.377 |
| FAISS HNSW M=16, ef=64 | 0.975 | 0.946 | 0.833 | 0.55 |
| FAISS HNSW M=16, ef=128 | 0.994 | 0.978 | 1.48 | 0.874 |
| FAISS HNSW M=16, ef=256 | 0.994 | 0.992 | 2.57 | 1.51 |
| FAISS HNSW M=16, ef=512 | 0.998 | 0.995 | 4.2 | 3.33 |
| FAISS IVF-Flat, nprobe=2 | 0.368 | 0.330 | 0.293 | 0.251 |
| FAISS IVF-Flat, nprobe=8 | 0.591 | 0.584 | 0.422 | 0.319 |
| FAISS IVF-Flat, nprobe=32 | 0.761 | 0.776 | 0.977 | 0.821 |
| FAISS IVF-Flat, nprobe=128 | 0.929 | 0.916 | 3.7 | 3.03 |
