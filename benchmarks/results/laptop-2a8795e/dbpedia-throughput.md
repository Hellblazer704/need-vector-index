# The sample was too close to call, and nothing clearly fitted.

- Index needed? The sample's answer was too close to call (too_close / needed)
- True best: FAISS HNSW M=16, ef=32
  - measured: recall 0.965, p95 0.521 ms, 6,414 queries/s, 239 MB, build 24 s

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 28% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=32 | yes | 0.965 | 0.521 | 6,414 | 239 | 24 | 0.4513 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.955 | 0.756 | 6,544 | 241 | 21.8 | 0.6092 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.597 | 0.392 | 19,418 | 239 | 6.82 | 0.3873 | no: recall 0.597 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.805 | 0.589 | 8,764 | 239 | 6.82 | 0.5544 | no: recall 0.805 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.991 | 0.883 | 3,574 | 239 | 24 | 0.7759 | no: 3.57e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=32 | yes | 0.978 | 1.05 | 5,000 | 246 | 27.7 | 0.7814 | no: 5e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=64 | yes | 0.986 | 1.25 | 3,742 | 241 | 21.8 | 0.9996 | no: 3.74e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=4 | no | 0.975 | 1.21 | 3,396 | 241 | 0.727 | 1.188 | no: 3.4e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=4 | no | 0.940 | 1.39 | 3,360 | 65.8 | 1.78 | 1.212 | no: 3.36e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.936 | 1.42 | 2,749 | 239 | 6.82 | 1.238 | no: 2.75e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=128 | yes | 0.997 | 1.49 | 2,109 | 239 | 24 | 1.294 | no: 2.11e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.995 | 1.7 | 3,389 | 246 | 27.7 | 1.305 | no: 3.39e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=16 | no | 0.953 | 1.49 | 3,321 | 65.8 | 1.78 | 1.364 | no: 3.32e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 1.47 | 2,737 | 241 | 0.727 | 1.46 | no: 2.74e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.997 | 2.03 | 2,205 | 241 | 21.8 | 1.591 | no: 2.2e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 2.71 | 1,837 | 246 | 27.7 | 1.874 | no: 1.84e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=64 | no | 0.953 | 2.26 | 1,899 | 65.8 | 1.78 | 2.134 | no: 1.9e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.999 | 2.72 | 1,231 | 239 | 24 | 2.332 | no: 1.23e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 3.4 | 1,440 | 241 | 21.8 | 2.535 | no: 1.44e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 2.73 | 1,539 | 241 | 0.727 | 2.537 | no: 1.54e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 4.38 | 1,105 | 246 | 27.7 | 3.172 | no: 1.11e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.994 | 3.88 | 674 | 239 | 6.82 | 3.702 | no: 674 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.999 | 5.34 | 689 | 239 | 24 | 4.566 | no: 689 queries/s is under 5000 |
| int8 scan | no | 0.953 | 4.72 | 514 | 58.5 | 1.08 | 4.582 | no: 514 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 4.76 | 546 | 292 | 1.03 | 4.648 | no: 546 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 6.08 | 670 | 241 | 21.8 | 4.66 | no: 670 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 4.83 | 519 | 292 | 1.03 | 4.69 | no: 519 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 7.79 | 684 | 246 | 27.7 | 5.78 | no: 684 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 14.4 | 139 | 233 | 5.65e-05 | 13.81 | no: 139 queries/s is under 5000 |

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
