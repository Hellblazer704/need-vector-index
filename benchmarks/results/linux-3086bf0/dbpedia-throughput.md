# MISS: the sample-based pick fails the targets at full size.

- Index needed? The sample's answer was right (not_needed_but_cheaper / not_needed_but_cheaper)
- Pick: hnswlib HNSW M=16, ef=32
  - predicted: recall 0.943, p95 0.374 ms, 9,167 queries/s, 241 MB, build 16 s
  - measured: recall 0.893, p95 0.337 ms, 15,921 queries/s, 241 MB, build 7.95 s
  - fails: recall 0.893 is below 0.9
- True best: FAISS HNSW M=16, ef=32
  - measured: recall 0.916, p95 0.349 ms, 11,081 queries/s, 239 MB, build 16.5 s

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 10% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=32 | yes | 0.916 | 0.349 | 11,081 | 239 | 16.5 | 0.2987 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.946 | 0.354 | 11,325 | 65.8 | 0.693 | 0.3374 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.979 | 0.355 | 9,221 | 241 | 0.284 | 0.3612 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.945 | 0.505 | 8,736 | 246 | 9.05 | 0.4127 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.944 | 0.52 | 9,586 | 241 | 7.95 | 0.4328 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.958 | 0.472 | 9,146 | 65.8 | 0.693 | 0.4445 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 0.46 | 8,245 | 241 | 0.284 | 0.4577 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.957 | 0.523 | 6,786 | 239 | 16.5 | 0.4586 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.978 | 0.86 | 5,166 | 241 | 7.95 | 0.7043 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.343 | 0.206 | 65,177 | 239 | 3.17 | 0.2041 | no: recall 0.343 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.893 | 0.337 | 15,921 | 241 | 7.95 | 0.2761 | no: recall 0.893 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.567 | 0.311 | 31,961 | 239 | 3.17 | 0.2957 | no: recall 0.567 is below 0.9 |
| hnswlib HNSW M=32, ef=64 | yes | 0.975 | 0.738 | 4,616 | 246 | 9.05 | 0.6188 | no: 4.62e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=128 | yes | 0.986 | 0.873 | 4,082 | 239 | 16.5 | 0.7597 | no: 4.08e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=64 | no | 0.958 | 0.805 | 4,988 | 65.8 | 0.693 | 0.7681 | no: 4.99e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.771 | 0.927 | 4,688 | 239 | 3.17 | 0.8257 | no: recall 0.771 is below 0.9; 4.69e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.917 | 4,066 | 241 | 0.284 | 0.8845 | no: 4.07e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 0.988 | 1.2 | 3,894 | 246 | 9.05 | 1.005 | no: 3.89e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.995 | 1.49 | 2,327 | 239 | 16.5 | 1.264 | no: 2.33e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.993 | 1.65 | 2,475 | 241 | 7.95 | 1.36 | no: 2.47e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 0.997 | 2.21 | 1,457 | 246 | 9.05 | 1.83 | no: 1.46e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.998 | 2.79 | 1,165 | 239 | 16.5 | 2.48 | no: 1.17e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 0.998 | 3.14 | 1,021 | 241 | 7.95 | 2.74 | no: 1.02e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.917 | 3.39 | 1,057 | 239 | 3.17 | 3.117 | no: 1.06e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 0.999 | 4.38 | 928 | 246 | 9.05 | 3.892 | no: 928 queries/s is under 5000 |
| int8 scan | no | 0.958 | 5.48 | 679 | 58.5 | 0.393 | 5.072 | no: 679 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 5.47 | 607 | 292 | 0.395 | 5.152 | no: 607 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 5.52 | 545 | 292 | 0.395 | 5.155 | no: 545 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 18.2 | 209 | 233 | 3.78e-05 | 17.36 | no: 209 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 17.5 | 18.2 |
| int8 scan | 0.956 | 0.958 | 5.16 | 5.48 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 3.18 | 5.47 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 3.4 | 5.52 |
| binary scan + int8 rerank, oversample=4 | 0.921 | 0.946 | 0.374 | 0.354 |
| binary scan + int8 rerank, oversample=16 | 0.956 | 0.958 | 0.448 | 0.472 |
| binary scan + int8 rerank, oversample=64 | 0.956 | 0.958 | 0.77 | 0.805 |
| binary scan + float32 rerank, oversample=4 | 0.948 | 0.979 | 0.365 | 0.355 |
| binary scan + float32 rerank, oversample=16 | 0.997 | 0.999 | 0.473 | 0.46 |
| binary scan + float32 rerank, oversample=64 | 0.999 | 1.000 | 0.885 | 0.917 |
| hnswlib HNSW M=16, ef=32 | 0.943 | 0.893 | 0.374 | 0.337 |
| hnswlib HNSW M=16, ef=64 | 0.986 | 0.944 | 0.743 | 0.52 |
| hnswlib HNSW M=16, ef=128 | 0.998 | 0.978 | 1.28 | 0.86 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.993 | 2.42 | 1.65 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.998 | 3.83 | 3.14 |
| hnswlib HNSW M=32, ef=32 | 0.960 | 0.945 | 0.554 | 0.505 |
| hnswlib HNSW M=32, ef=64 | 0.989 | 0.975 | 0.97 | 0.738 |
| hnswlib HNSW M=32, ef=128 | 0.999 | 0.988 | 1.79 | 1.2 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.997 | 2.95 | 2.21 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.999 | 4.7 | 4.38 |
| FAISS HNSW M=16, ef=32 | 0.930 | 0.916 | 0.489 | 0.349 |
| FAISS HNSW M=16, ef=64 | 0.992 | 0.957 | 0.819 | 0.523 |
| FAISS HNSW M=16, ef=128 | 0.998 | 0.986 | 1.41 | 0.873 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.995 | 2.54 | 1.49 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.998 | 4.18 | 2.79 |
| FAISS IVF-Flat, nprobe=2 | 0.385 | 0.343 | 0.279 | 0.206 |
| FAISS IVF-Flat, nprobe=8 | 0.618 | 0.567 | 0.442 | 0.311 |
| FAISS IVF-Flat, nprobe=32 | 0.778 | 0.771 | 1.12 | 0.927 |
| FAISS IVF-Flat, nprobe=128 | 0.932 | 0.917 | 4.37 | 3.39 |
