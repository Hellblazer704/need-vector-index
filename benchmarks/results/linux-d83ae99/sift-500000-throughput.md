# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (needed / needed)
- Pick: FAISS HNSW M=16, ef=32
  - predicted: recall 0.961, p95 0.0973 ms, 79,642 queries/s, 328 MB, build 25.4 s
  - measured: recall 0.928, p95 0.108 ms, 66,845 queries/s, 328 MB, build 50.8 s
- True best: FAISS HNSW M=16, ef=32
  - measured: recall 0.928, p95 0.108 ms, 66,845 queries/s, 328 MB, build 50.8 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 500,000 rows x 128 dimensions, l2 (predicted from samples of 12,500, 25,000, 50,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 4% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=32 | yes | 0.928 | 0.108 | 66,845 | 328 | 50.8 | 0.1266 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.934 | 0.107 | 48,436 | 354 | 44.7 | 0.1332 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.956 | 0.127 | 45,392 | 418 | 49.4 | 0.1502 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.976 | 0.189 | 29,575 | 328 | 50.8 | 0.1964 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.977 | 0.198 | 25,841 | 354 | 44.7 | 0.2056 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.986 | 0.232 | 23,988 | 418 | 49.4 | 0.2328 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.996 | 0.341 | 13,734 | 354 | 44.7 | 0.3354 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.995 | 0.359 | 14,845 | 328 | 50.8 | 0.341 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 0.414 | 13,309 | 418 | 49.4 | 0.3754 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 0.939 | 0.434 | 13,981 | 261 | 12.6 | 0.3845 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 0.644 | 7,794 | 354 | 44.7 | 0.5826 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.998 | 0.65 | 7,136 | 328 | 50.8 | 0.6017 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 0.748 | 7,079 | 418 | 49.4 | 0.6407 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.416 | 0.0647 | 109,651 | 261 | 12.6 | 0.08357 | no: recall 0.416 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.726 | 0.154 | 44,911 | 261 | 12.6 | 0.1484 | no: recall 0.726 is below 0.9 |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 1.14 | 4,171 | 354 | 44.7 | 0.9952 | no: 4.17e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 1.21 | 2,865 | 328 | 50.8 | 1.075 | no: 2.86e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 0.999 | 1.31 | 3,614 | 418 | 49.4 | 1.098 | no: 3.61e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.995 | 1.36 | 3,769 | 261 | 12.6 | 1.185 | no: 3.77e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=4 | no | 0.304 | 1.83 | 2,045 | 76 | 0.65 | 1.792 | no: recall 0.304 is below 0.9; 2.05e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=4 | no | 0.304 | 1.83 | 1,441 | 264 | 0.215 | 1.803 | no: recall 0.304 is below 0.9; 1.44e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=16 | no | 0.505 | 1.88 | 1,989 | 76 | 0.65 | 1.85 | no: recall 0.505 is below 0.9; 1.99e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=16 | no | 0.506 | 1.88 | 1,973 | 264 | 0.215 | 1.855 | no: recall 0.506 is below 0.9; 1.97e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=64 | no | 0.721 | 2.21 | 1,704 | 76 | 0.65 | 2.133 | no: recall 0.721 is below 0.9; 1.7e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=64 | no | 0.723 | 2.21 | 1,535 | 264 | 0.215 | 2.148 | no: recall 0.723 is below 0.9; 1.54e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 9.04 | 465 | 324 | 0.442 | 8.523 | no: 465 queries/s is under 5000 |
| int8 scan | no | 0.973 | 9.15 | 490 | 68 | 0.45 | 8.651 | no: 490 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 9.16 | 487 | 324 | 0.442 | 8.731 | no: 487 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 16.5 | 211 | 256 | 3.55e-05 | 15.66 | no: 211 queries/s is under 5000 |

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
