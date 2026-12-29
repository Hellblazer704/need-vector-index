# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: binary scan + float32 rerank, oversample=16
  - predicted: recall 0.997, p95 0.473 ms, 7,913 queries/s, 241 MB, build 0.285 s
  - measured: recall 0.999, p95 0.46 ms, 8,245 queries/s, 241 MB, build 0.284 s
- True best: binary scan + int8 rerank, oversample=16
  - measured: recall 0.958, p95 0.472 ms, 9,146 queries/s, 65.8 MB, build 0.693 s
- Extra cost of the pick: 252.0%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 10% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=16 | no | 0.958 | 0.472 | 9,146 | 65.8 | 0.693 | 0.008672 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.958 | 0.805 | 4,988 | 65.8 | 0.693 | 0.008996 | yes |
| int8 scan | no | 0.958 | 5.48 | 679 | 58.5 | 0.393 | 0.01238 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.979 | 0.355 | 9,221 | 241 | 0.284 | 0.03043 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 0.46 | 8,245 | 241 | 0.284 | 0.03053 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.917 | 4,066 | 241 | 0.284 | 0.03095 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.957 | 0.523 | 6,786 | 239 | 16.5 | 0.03097 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.978 | 0.86 | 5,166 | 241 | 7.95 | 0.03115 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.986 | 0.873 | 4,082 | 239 | 16.5 | 0.03127 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.975 | 0.738 | 4,616 | 246 | 9.05 | 0.03172 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.995 | 1.49 | 2,327 | 239 | 16.5 | 0.03178 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.993 | 1.65 | 2,475 | 241 | 7.95 | 0.0318 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.988 | 1.2 | 3,894 | 246 | 9.05 | 0.03211 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.997 | 2.21 | 1,457 | 246 | 9.05 | 0.03293 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.998 | 2.79 | 1,165 | 239 | 16.5 | 0.03299 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.998 | 3.14 | 1,021 | 241 | 7.95 | 0.03318 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.999 | 4.38 | 928 | 246 | 9.05 | 0.03499 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 5.47 | 607 | 292 | 0.395 | 0.04162 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 5.52 | 545 | 292 | 0.395 | 0.04162 | yes |
| exact float32 scan | no | 1.000 | 18.2 | 209 | 233 | 3.78e-05 | 0.04651 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.946 | 0.354 | 11,325 | 65.8 | 0.693 | 0.008565 | no: recall 0.946 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.343 | 0.206 | 65,177 | 239 | 3.17 | 0.03014 | no: recall 0.343 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.567 | 0.311 | 31,961 | 239 | 3.17 | 0.03023 | no: recall 0.567 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.893 | 0.337 | 15,921 | 241 | 7.95 | 0.03072 | no: recall 0.893 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.771 | 0.927 | 4,688 | 239 | 3.17 | 0.03076 | no: recall 0.771 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.916 | 0.349 | 11,081 | 239 | 16.5 | 0.03081 | no: recall 0.916 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.944 | 0.52 | 9,586 | 241 | 7.95 | 0.03087 | no: recall 0.944 is below 0.95 |
| hnswlib HNSW M=32, ef=32 | yes | 0.945 | 0.505 | 8,736 | 246 | 9.05 | 0.03152 | no: recall 0.945 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.917 | 3.39 | 1,057 | 239 | 3.17 | 0.03305 | no: recall 0.917 is below 0.95 |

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
