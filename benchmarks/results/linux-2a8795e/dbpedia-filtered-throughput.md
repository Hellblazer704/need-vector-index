# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: binary scan + int8 rerank, oversample=16
  - predicted: recall 0.929, p95 0.528 ms, 12,100 queries/s, 65.8 MB, build 0.673 s
  - measured: recall 0.952, p95 0.511 ms, 11,833 queries/s, 65.8 MB, build 0.666 s
- True best: binary scan + int8 rerank, oversample=4
  - measured: recall 0.941, p95 0.422 ms, 14,468 queries/s, 65.8 MB, build 0.666 s
- Extra cost of the pick: 26.2%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 347 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 3% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=4 | no | 0.941 | 0.422 | 14,468 | 65.8 | 0.666 | 0.2831 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.980 | 0.418 | 15,376 | 241 | 0.278 | 0.2995 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.952 | 0.511 | 11,833 | 65.8 | 0.666 | 0.3574 | yes |
| binary scan + float32 rerank, oversample=16 | no | 1.000 | 0.53 | 10,965 | 241 | 0.278 | 0.3981 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.943 | 0.539 | 9,267 | 239 | 8.4 | 0.4695 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 0.908 | 0.888 | 7,593 | 239 | 1.86 | 0.6111 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.952 | 0.825 | 7,131 | 65.8 | 0.666 | 0.6142 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.932 | 5,819 | 241 | 0.278 | 0.7295 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.975 | 0.91 | 5,521 | 239 | 8.4 | 0.7546 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.511 | 0.308 | 17,489 | 239 | 1.86 | 0.2865 | no: recall 0.511 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.882 | 0.389 | 14,598 | 239 | 8.4 | 0.334 | no: recall 0.882 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.742 | 0.429 | 13,896 | 239 | 1.86 | 0.3591 | no: recall 0.742 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.974 | 4.45 | 3,624 | 241 | 7.68 | 1.204 | no: 3.62e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.988 | 1.51 | 3,190 | 239 | 8.4 | 1.208 | no: 3.19e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.985 | 2.59 | 3,034 | 239 | 1.86 | 1.52 | no: 3.03e+03 queries/s is under 5000 |
| int8 scan | no | 0.952 | 2.52 | 2,688 | 58.5 | 0.391 | 1.533 | no: 2.69e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=32 | yes | 0.986 | 6.08 | 2,861 | 246 | 8.83 | 1.568 | no: 2.86e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 2.78 | 2,431 | 292 | 0.389 | 1.668 | no: 2.43e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 2.99 | 2,756 | 292 | 0.389 | 1.741 | no: 2.76e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.994 | 2.61 | 1,747 | 239 | 8.4 | 2.058 | no: 1.75e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=64 | yes | 0.996 | 8.57 | 1,624 | 241 | 7.68 | 2.248 | no: 1.62e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.995 | 10.7 | 1,543 | 246 | 8.83 | 2.799 | no: 1.54e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.998 | 21.4 | 1,210 | 241 | 7.68 | 3.518 | no: 1.21e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 0.999 | 24.1 | 1,036 | 246 | 8.83 | 4.366 | no: 1.04e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 29.9 | 785 | 241 | 7.68 | 5.549 | no: 785 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 31.4 | 672 | 246 | 8.83 | 6.267 | no: 672 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 31.7 | 523 | 241 | 7.68 | 8.213 | no: 523 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 15.4 | 539 | 233 | 3.15e-05 | 8.539 | no: 539 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 32.1 | 477 | 246 | 8.83 | 8.89 | no: 477 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 15.1 | 15.4 |
| int8 scan | 0.946 | 0.952 | 2.97 | 2.52 |
| int8 scan + float32 rerank, oversample=2 | 0.985 | 1.000 | 2.85 | 2.99 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 2.78 | 2.78 |
| binary scan + int8 rerank, oversample=4 | 0.866 | 0.941 | 0.441 | 0.422 |
| binary scan + int8 rerank, oversample=16 | 0.929 | 0.952 | 0.528 | 0.511 |
| binary scan + int8 rerank, oversample=64 | 0.937 | 0.952 | 0.842 | 0.825 |
| binary scan + float32 rerank, oversample=4 | 0.900 | 0.980 | 0.436 | 0.418 |
| binary scan + float32 rerank, oversample=16 | 0.989 | 1.000 | 0.541 | 0.53 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.945 | 0.932 |
| hnswlib HNSW M=16, ef=32 | 0.958 | 0.974 | 1.9 | 4.45 |
| hnswlib HNSW M=16, ef=64 | 0.986 | 0.996 | 2.63 | 8.57 |
| hnswlib HNSW M=16, ef=128 | 0.999 | 0.998 | 3.53 | 21.4 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 4.44 | 29.9 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 5.59 | 31.7 |
| hnswlib HNSW M=32, ef=32 | 0.979 | 0.986 | 2.07 | 6.08 |
| hnswlib HNSW M=32, ef=64 | 0.994 | 0.995 | 2.81 | 10.7 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.999 | 3.71 | 24.1 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 4.59 | 31.4 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 5.64 | 32.1 |
| FAISS HNSW M=16, ef=32 | 0.856 | 0.882 | 0.286 | 0.389 |
| FAISS HNSW M=16, ef=64 | 0.931 | 0.943 | 0.401 | 0.539 |
| FAISS HNSW M=16, ef=128 | 0.978 | 0.975 | 0.686 | 0.91 |
| FAISS HNSW M=16, ef=256 | 0.988 | 0.988 | 1.34 | 1.51 |
| FAISS HNSW M=16, ef=512 | 0.991 | 0.994 | 2.75 | 2.61 |
| FAISS IVF-Flat, nprobe=2 | 0.366 | 0.511 | 0.342 | 0.308 |
| FAISS IVF-Flat, nprobe=8 | 0.680 | 0.742 | 0.486 | 0.429 |
| FAISS IVF-Flat, nprobe=32 | 0.868 | 0.908 | 1.15 | 0.888 |
| FAISS IVF-Flat, nprobe=128 | 0.974 | 0.985 | 3.51 | 2.59 |
