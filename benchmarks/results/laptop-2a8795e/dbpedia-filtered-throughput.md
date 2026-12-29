# The sample was too close to call, and nothing clearly fitted.

- Index needed? The sample's answer was too close to call (too_close / not_needed)
- True best: binary scan + float32 rerank, oversample=4
  - measured: recall 0.980, p95 1.29 ms, 5,289 queries/s, 241 MB, build 0.619 s

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 347 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 14% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + float32 rerank, oversample=4 | no | 0.980 | 1.29 | 5,289 | 241 | 0.619 | 0.7683 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.511 | 0.208 | 20,021 | 239 | 2.42 | 0.1898 | no: recall 0.511 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.742 | 0.373 | 10,974 | 239 | 2.42 | 0.2818 | no: recall 0.742 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.882 | 0.517 | 7,017 | 239 | 21.6 | 0.3996 | no: recall 0.882 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.943 | 0.601 | 3,287 | 239 | 21.6 | 0.524 | no: 3.29e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.908 | 0.878 | 4,806 | 239 | 2.42 | 0.5947 | no: 4.81e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=4 | no | 0.941 | 1.28 | 4,749 | 65.8 | 1.8 | 0.8498 | no: 4.75e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=128 | yes | 0.975 | 1.19 | 2,814 | 239 | 21.6 | 0.9172 | no: 2.81e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=16 | no | 0.952 | 1.54 | 3,969 | 65.8 | 1.8 | 1.043 | no: 3.97e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=16 | no | 1.000 | 1.63 | 3,794 | 241 | 0.619 | 1.095 | no: 3.79e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.988 | 1.74 | 1,768 | 239 | 21.6 | 1.408 | no: 1.77e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=64 | no | 0.952 | 2.32 | 2,475 | 65.8 | 1.8 | 1.631 | no: 2.48e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.985 | 3.14 | 1,612 | 239 | 2.42 | 1.916 | no: 1.61e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=32 | yes | 0.981 | 7.99 | 1,474 | 241 | 20.3 | 1.993 | no: 1.47e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 2.8 | 2,059 | 241 | 0.619 | 1.996 | no: 2.06e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=32 | yes | 0.987 | 8.01 | 1,280 | 246 | 22.3 | 2.212 | no: 1.28e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.994 | 3.03 | 963 | 239 | 21.6 | 2.475 | no: 963 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=64 | yes | 0.994 | 15.1 | 801 | 241 | 20.3 | 3.475 | no: 801 queries/s is under 5000 |
| int8 scan | no | 0.952 | 5.86 | 923 | 58.5 | 1.08 | 3.75 | no: 923 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 5.85 | 886 | 292 | 1.09 | 3.81 | no: 886 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.998 | 18.1 | 675 | 246 | 22.3 | 3.815 | no: 675 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 5.91 | 765 | 292 | 1.09 | 3.832 | no: 765 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.998 | 31 | 489 | 241 | 20.3 | 5.821 | no: 489 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 0.999 | 33.8 | 486 | 246 | 22.3 | 6.302 | no: 486 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 45.2 | 336 | 241 | 20.3 | 8.639 | no: 336 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 16.8 | 159 | 233 | 5.78e-05 | 10.18 | no: 159 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 49 | 337 | 246 | 22.3 | 10.26 | no: 337 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 46.4 | 282 | 241 | 20.3 | 12.14 | no: 282 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 48.1 | 222 | 246 | 22.3 | 13.78 | no: 222 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 16.8 | 16.8 |
| int8 scan | 0.946 | 0.952 | 5.74 | 5.86 |
| int8 scan + float32 rerank, oversample=2 | 0.985 | 1.000 | 5.94 | 5.85 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 5.9 | 5.91 |
| binary scan + int8 rerank, oversample=4 | 0.866 | 0.941 | 1.22 | 1.28 |
| binary scan + int8 rerank, oversample=16 | 0.929 | 0.952 | 1.46 | 1.54 |
| binary scan + int8 rerank, oversample=64 | 0.937 | 0.952 | 2.41 | 2.32 |
| binary scan + float32 rerank, oversample=4 | 0.900 | 0.980 | 1.21 | 1.29 |
| binary scan + float32 rerank, oversample=16 | 0.989 | 1.000 | 1.54 | 1.63 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 2.73 | 2.8 |
| hnswlib HNSW M=16, ef=32 | 0.956 | 0.981 | 5.43 | 7.99 |
| hnswlib HNSW M=16, ef=64 | 0.981 | 0.994 | 7.82 | 15.1 |
| hnswlib HNSW M=16, ef=128 | 0.999 | 0.998 | 10.2 | 31 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 12.8 | 45.2 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 16.2 | 46.4 |
| hnswlib HNSW M=32, ef=32 | 0.968 | 0.987 | 5.92 | 8.01 |
| hnswlib HNSW M=32, ef=64 | 0.992 | 0.998 | 7.82 | 18.1 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.999 | 11.2 | 33.8 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 13.4 | 49 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 16.2 | 48.1 |
| FAISS HNSW M=16, ef=32 | 0.856 | 0.882 | 0.865 | 0.517 |
| FAISS HNSW M=16, ef=64 | 0.931 | 0.943 | 1.4 | 0.601 |
| FAISS HNSW M=16, ef=128 | 0.978 | 0.975 | 3.22 | 1.19 |
| FAISS HNSW M=16, ef=256 | 0.988 | 0.988 | 5.56 | 1.74 |
| FAISS HNSW M=16, ef=512 | 0.991 | 0.994 | 10.5 | 3.03 |
| FAISS IVF-Flat, nprobe=2 | 0.366 | 0.511 | 0.548 | 0.208 |
| FAISS IVF-Flat, nprobe=8 | 0.680 | 0.742 | 0.993 | 0.373 |
| FAISS IVF-Flat, nprobe=32 | 0.868 | 0.908 | 1.85 | 0.878 |
| FAISS IVF-Flat, nprobe=128 | 0.974 | 0.985 | 5.2 | 3.14 |
