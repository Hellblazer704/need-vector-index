# The sample was too close to call, and nothing clearly fitted.

- Index needed? The sample's answer was too close to call (too_close / needed)
- True best: FAISS HNSW M=16, ef=32
  - measured: recall 0.965, p95 0.521 ms, 6,414 queries/s, 239 MB, build 24 s

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.9, p95 of at most 1 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 28% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 100 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=32 | yes | 0.965 | 0.521 | 6,414 | 239 | 24 | 0.07299 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.955 | 0.756 | 6,544 | 241 | 21.8 | 0.08891 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.991 | 0.883 | 3,574 | 239 | 24 | 0.1054 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.597 | 0.392 | 19,418 | 239 | 6.82 | 0.06604 | no: recall 0.597 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.805 | 0.589 | 8,764 | 239 | 6.82 | 0.08276 | no: recall 0.805 is below 0.9 |
| hnswlib HNSW M=32, ef=32 | yes | 0.978 | 1.05 | 5,000 | 246 | 27.7 | 0.1069 | no: p95 1.05 ms is over 1 ms |
| hnswlib HNSW M=16, ef=64 | yes | 0.986 | 1.25 | 3,742 | 241 | 21.8 | 0.128 | no: p95 1.25 ms is over 1 ms |
| binary scan + int8 rerank, oversample=4 | no | 0.940 | 1.39 | 3,360 | 65.8 | 1.78 | 0.1286 | no: p95 1.39 ms is over 1 ms |
| binary scan + int8 rerank, oversample=16 | no | 0.953 | 1.49 | 3,321 | 65.8 | 1.78 | 0.1438 | no: p95 1.49 ms is over 1 ms |
| binary scan + float32 rerank, oversample=4 | no | 0.975 | 1.21 | 3,396 | 241 | 0.727 | 0.1459 | no: p95 1.21 ms is over 1 ms |
| FAISS IVF-Flat, nprobe=32 | yes | 0.936 | 1.42 | 2,749 | 239 | 6.82 | 0.1511 | no: p95 1.42 ms is over 1 ms |
| FAISS HNSW M=16, ef=128 | yes | 0.997 | 1.49 | 2,109 | 239 | 24 | 0.1573 | no: p95 1.49 ms is over 1 ms |
| hnswlib HNSW M=32, ef=64 | yes | 0.995 | 1.7 | 3,389 | 246 | 27.7 | 0.1593 | no: p95 1.7 ms is over 1 ms |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 1.47 | 2,737 | 241 | 0.727 | 0.173 | no: p95 1.47 ms is over 1 ms |
| hnswlib HNSW M=16, ef=128 | yes | 0.997 | 2.03 | 2,205 | 241 | 21.8 | 0.1871 | no: p95 2.03 ms is over 1 ms |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 2.71 | 1,837 | 246 | 27.7 | 0.2162 | no: p95 2.71 ms is over 1 ms |
| binary scan + int8 rerank, oversample=64 | no | 0.953 | 2.26 | 1,899 | 65.8 | 1.78 | 0.2208 | no: p95 2.26 ms is over 1 ms |
| FAISS HNSW M=16, ef=256 | yes | 0.999 | 2.72 | 1,231 | 239 | 24 | 0.261 | no: p95 2.72 ms is over 1 ms |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 2.73 | 1,539 | 241 | 0.727 | 0.2808 | no: p95 2.73 ms is over 1 ms |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 3.4 | 1,440 | 241 | 21.8 | 0.2815 | no: p95 3.4 ms is over 1 ms |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 4.38 | 1,105 | 246 | 27.7 | 0.346 | no: p95 4.38 ms is over 1 ms |
| FAISS IVF-Flat, nprobe=128 | yes | 0.994 | 3.88 | 674 | 239 | 6.82 | 0.3976 | no: p95 3.88 ms is over 1 ms |
| int8 scan | no | 0.953 | 4.72 | 514 | 58.5 | 1.08 | 0.4648 | no: p95 4.72 ms is over 1 ms |
| FAISS HNSW M=16, ef=512 | yes | 0.999 | 5.34 | 689 | 239 | 24 | 0.4845 | no: p95 5.34 ms is over 1 ms |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 6.08 | 670 | 241 | 21.8 | 0.494 | no: p95 6.08 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 4.76 | 546 | 292 | 1.03 | 0.4976 | no: p95 4.76 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 4.83 | 519 | 292 | 1.03 | 0.5018 | no: p95 4.83 ms is over 1 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 7.79 | 684 | 246 | 27.7 | 0.6068 | no: p95 7.79 ms is over 1 ms |
| exact float32 scan | no | 1.000 | 14.4 | 139 | 233 | 5.65e-05 | 1.407 | no: p95 14.4 ms is over 1 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 14.9 | 14.4 |
| int8 scan | 0.955 | 0.953 | 4.56 | 4.72 |
| int8 scan + float32 rerank, oversample=2 | 0.989 | 1.000 | 4.87 | 4.76 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 5.2 | 4.83 |
| binary scan + int8 rerank, oversample=4 | 0.857 | 0.940 | 1.18 | 1.39 |
| binary scan + int8 rerank, oversample=16 | 0.926 | 0.953 | 1.4 | 1.49 |
| binary scan + int8 rerank, oversample=64 | 0.931 | 0.953 | 2.24 | 2.26 |
| binary scan + float32 rerank, oversample=4 | 0.890 | 0.975 | 1.27 | 1.21 |
| binary scan + float32 rerank, oversample=16 | 0.991 | 0.999 | 1.57 | 1.47 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 2.79 | 2.73 |
| hnswlib HNSW M=16, ef=32 | 0.939 | 0.955 | 1.25 | 0.756 |
| hnswlib HNSW M=16, ef=64 | 0.969 | 0.986 | 2.12 | 1.25 |
| hnswlib HNSW M=16, ef=128 | 0.998 | 0.997 | 3.49 | 2.03 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 5.55 | 3.4 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.999 | 8.44 | 6.08 |
| hnswlib HNSW M=32, ef=32 | 0.960 | 0.978 | 1.4 | 1.05 |
| hnswlib HNSW M=32, ef=64 | 0.990 | 0.995 | 2.34 | 1.7 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.998 | 4 | 2.71 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 6.09 | 4.38 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 9.42 | 7.79 |
| FAISS HNSW M=16, ef=32 | 0.926 | 0.965 | 1.07 | 0.521 |
| FAISS HNSW M=16, ef=64 | 0.980 | 0.991 | 1.73 | 0.883 |
| FAISS HNSW M=16, ef=128 | 0.996 | 0.997 | 3.13 | 1.49 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.999 | 5.43 | 2.72 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.999 | 10.6 | 5.34 |
| FAISS IVF-Flat, nprobe=2 | 0.475 | 0.597 | 0.49 | 0.392 |
| FAISS IVF-Flat, nprobe=8 | 0.782 | 0.805 | 0.865 | 0.589 |
| FAISS IVF-Flat, nprobe=32 | 0.932 | 0.936 | 2.15 | 1.42 |
| FAISS IVF-Flat, nprobe=128 | 0.988 | 0.994 | 5.22 | 3.88 |
