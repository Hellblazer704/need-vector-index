# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.982, p95 7.75 ms, 1,030 queries/s, 68 MB, build 0.429 s
  - measured: recall 0.973, p95 9.15 ms, 490 queries/s, 68 MB, build 0.45 s
- True best: int8 scan
  - measured: recall 0.973, p95 9.15 ms, 490 queries/s, 68 MB, build 0.45 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 500,000 rows x 128 dimensions, l2 (predicted from samples of 12,500, 25,000, 50,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 4% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.973 | 9.15 | 490 | 68 | 0.45 | 0.01715 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.995 | 1.36 | 3,769 | 261 | 12.6 | 0.03441 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.976 | 0.189 | 29,575 | 328 | 50.8 | 0.04335 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.995 | 0.359 | 14,845 | 328 | 50.8 | 0.04349 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.998 | 0.65 | 7,136 | 328 | 50.8 | 0.04375 | yes |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 1.21 | 2,865 | 328 | 50.8 | 0.04422 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.977 | 0.198 | 25,841 | 354 | 44.7 | 0.04651 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.996 | 0.341 | 13,734 | 354 | 44.7 | 0.04664 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 0.644 | 7,794 | 354 | 44.7 | 0.04688 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 1.14 | 4,171 | 354 | 44.7 | 0.0473 | yes |
| exact float32 scan | no | 1.000 | 16.5 | 211 | 256 | 3.55e-05 | 0.04762 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 9.04 | 465 | 324 | 0.442 | 0.04899 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 9.16 | 487 | 324 | 0.442 | 0.0492 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.956 | 0.127 | 45,392 | 418 | 49.4 | 0.05464 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.986 | 0.232 | 23,988 | 418 | 49.4 | 0.05472 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 0.414 | 13,309 | 418 | 49.4 | 0.05487 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 0.748 | 7,079 | 418 | 49.4 | 0.05513 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.999 | 1.31 | 3,614 | 418 | 49.4 | 0.05559 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.304 | 1.83 | 2,045 | 76 | 0.65 | 0.01129 | no: recall 0.304 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.505 | 1.88 | 1,989 | 76 | 0.65 | 0.01135 | no: recall 0.505 is below 0.95 |
| binary scan + int8 rerank, oversample=64 | no | 0.721 | 2.21 | 1,704 | 76 | 0.65 | 0.01163 | no: recall 0.721 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.416 | 0.0647 | 109,651 | 261 | 12.6 | 0.03331 | no: recall 0.416 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.726 | 0.154 | 44,911 | 261 | 12.6 | 0.03337 | no: recall 0.726 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.939 | 0.434 | 13,981 | 261 | 12.6 | 0.03361 | no: recall 0.939 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.304 | 1.83 | 1,441 | 264 | 0.215 | 0.03477 | no: recall 0.304 is below 0.95 |
| binary scan + float32 rerank, oversample=16 | no | 0.506 | 1.88 | 1,973 | 264 | 0.215 | 0.03482 | no: recall 0.506 is below 0.95 |
| binary scan + float32 rerank, oversample=64 | no | 0.723 | 2.21 | 1,535 | 264 | 0.215 | 0.03512 | no: recall 0.723 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.928 | 0.108 | 66,845 | 328 | 50.8 | 0.04328 | no: recall 0.928 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.934 | 0.107 | 48,436 | 354 | 44.7 | 0.04643 | no: recall 0.934 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 15.2 | 16.5 |
| int8 scan | 0.982 | 0.973 | 7.75 | 9.15 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 4.43 | 9.16 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 4.51 | 9.04 |
| binary scan + int8 rerank, oversample=4 | 0.196 | 0.304 | 1.76 | 1.83 |
| binary scan + int8 rerank, oversample=16 | 0.355 | 0.505 | 1.85 | 1.88 |
| binary scan + int8 rerank, oversample=64 | 0.561 | 0.721 | 2.14 | 2.21 |
| binary scan + float32 rerank, oversample=4 | 0.196 | 0.304 | 1.73 | 1.83 |
| binary scan + float32 rerank, oversample=16 | 0.351 | 0.506 | 1.8 | 1.88 |
| binary scan + float32 rerank, oversample=64 | 0.441 | 0.723 | 2.44 | 2.21 |
| hnswlib HNSW M=16, ef=32 | 0.918 | 0.934 | 0.0794 | 0.107 |
| hnswlib HNSW M=16, ef=64 | 0.978 | 0.977 | 0.142 | 0.198 |
| hnswlib HNSW M=16, ef=128 | 0.999 | 0.996 | 0.268 | 0.341 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 0.483 | 0.644 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.999 | 0.861 | 1.14 |
| hnswlib HNSW M=32, ef=32 | 0.954 | 0.956 | 0.108 | 0.127 |
| hnswlib HNSW M=32, ef=64 | 0.992 | 0.986 | 0.19 | 0.232 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.998 | 0.344 | 0.414 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 0.626 | 0.748 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.999 | 1.09 | 1.31 |
| FAISS HNSW M=16, ef=32 | 0.961 | 0.928 | 0.0973 | 0.108 |
| FAISS HNSW M=16, ef=64 | 0.992 | 0.976 | 0.133 | 0.189 |
| FAISS HNSW M=16, ef=128 | 0.999 | 0.995 | 0.276 | 0.359 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.998 | 0.513 | 0.65 |
| FAISS HNSW M=16, ef=512 | 1.000 | 1.000 | 1.02 | 1.21 |
| FAISS IVF-Flat, nprobe=2 | 0.342 | 0.416 | 0.071 | 0.0647 |
| FAISS IVF-Flat, nprobe=8 | 0.635 | 0.726 | 0.174 | 0.154 |
| FAISS IVF-Flat, nprobe=32 | 0.920 | 0.939 | 0.457 | 0.434 |
| FAISS IVF-Flat, nprobe=128 | 0.990 | 0.995 | 1.43 | 1.36 |
