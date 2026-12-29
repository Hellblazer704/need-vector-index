# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.955, p95 4.56 ms, 566 queries/s, 58.5 MB, build 1.13 s
  - measured: recall 0.953, p95 4.72 ms, 514 queries/s, 58.5 MB, build 1.08 s
- True best: binary scan + int8 rerank, oversample=16
  - measured: recall 0.953, p95 1.49 ms, 3,321 queries/s, 65.8 MB, build 1.78 s
- Extra cost of the pick: 23.9%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 28% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=16 | no | 0.953 | 1.49 | 3,321 | 65.8 | 1.78 | 0.009604 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.953 | 2.26 | 1,899 | 65.8 | 1.78 | 0.01037 | yes |
| int8 scan | no | 0.953 | 4.72 | 514 | 58.5 | 1.08 | 0.0119 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.975 | 1.21 | 3,396 | 241 | 0.727 | 0.03126 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.965 | 0.521 | 6,414 | 239 | 24 | 0.03138 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 1.47 | 2,737 | 241 | 0.727 | 0.03153 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.955 | 0.756 | 6,544 | 241 | 21.8 | 0.03168 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.991 | 0.883 | 3,574 | 239 | 24 | 0.0317 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.986 | 1.25 | 3,742 | 241 | 21.8 | 0.03207 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.997 | 1.49 | 2,109 | 239 | 24 | 0.03222 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 2.73 | 1,539 | 241 | 0.727 | 0.03261 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.997 | 2.03 | 2,205 | 241 | 21.8 | 0.03266 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.978 | 1.05 | 5,000 | 246 | 27.7 | 0.03273 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.995 | 1.7 | 3,389 | 246 | 27.7 | 0.03325 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.999 | 2.72 | 1,231 | 239 | 24 | 0.03326 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 3.4 | 1,440 | 241 | 21.8 | 0.0336 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 2.71 | 1,837 | 246 | 27.7 | 0.03382 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.994 | 3.88 | 674 | 239 | 6.82 | 0.03402 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 4.38 | 1,105 | 246 | 27.7 | 0.03512 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.999 | 5.34 | 689 | 239 | 24 | 0.03549 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 6.08 | 670 | 241 | 21.8 | 0.03573 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 7.79 | 684 | 246 | 27.7 | 0.03772 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 4.76 | 546 | 292 | 1.03 | 0.04112 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 4.83 | 519 | 292 | 1.03 | 0.04116 | yes |
| exact float32 scan | no | 1.000 | 14.4 | 139 | 233 | 5.65e-05 | 0.04296 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.940 | 1.39 | 3,360 | 65.8 | 1.78 | 0.009452 | no: recall 0.940 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.597 | 0.392 | 19,418 | 239 | 6.82 | 0.03071 | no: recall 0.597 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.805 | 0.589 | 8,764 | 239 | 6.82 | 0.03088 | no: recall 0.805 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.936 | 1.42 | 2,749 | 239 | 6.82 | 0.03156 | no: recall 0.936 is below 0.95 |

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
