# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed_but_cheaper / not_needed_but_cheaper)
- Pick: hnswlib HNSW M=32, ef=32
  - predicted: recall 0.965, p95 0.213 ms, 18,994 queries/s, 246 MB, build 14.5 s
  - measured: recall 0.975, p95 0.43 ms, 14,088 queries/s, 246 MB, build 8.64 s
- True best: FAISS HNSW M=16, ef=32
  - measured: recall 0.965, p95 0.293 ms, 23,401 queries/s, 239 MB, build 7.69 s
- Extra cost of the pick: 34.2%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 2% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=32 | yes | 0.965 | 0.293 | 23,401 | 239 | 7.69 | 0.2542 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.950 | 0.317 | 18,414 | 241 | 6.86 | 0.2571 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.975 | 0.43 | 14,088 | 246 | 8.64 | 0.3412 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.940 | 0.362 | 11,974 | 65.8 | 0.665 | 0.3413 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.975 | 0.354 | 12,356 | 241 | 0.279 | 0.3554 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.991 | 0.462 | 13,154 | 239 | 7.69 | 0.3925 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.984 | 0.501 | 11,228 | 241 | 6.86 | 0.4057 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.953 | 0.448 | 8,906 | 65.8 | 0.665 | 0.427 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.999 | 0.46 | 9,433 | 241 | 0.279 | 0.4608 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 0.992 | 0.713 | 8,004 | 246 | 8.64 | 0.5556 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.997 | 0.809 | 7,248 | 239 | 7.69 | 0.6666 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.997 | 0.859 | 6,439 | 241 | 6.86 | 0.6821 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 0.936 | 0.873 | 8,185 | 239 | 1.89 | 0.7433 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.953 | 0.771 | 5,511 | 65.8 | 0.665 | 0.7449 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.881 | 5,026 | 241 | 0.279 | 0.8552 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.597 | 0.225 | 69,360 | 239 | 1.89 | 0.2132 | no: recall 0.597 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.805 | 0.409 | 28,878 | 239 | 1.89 | 0.3678 | no: recall 0.805 is below 0.9 |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 1.22 | 4,743 | 246 | 8.64 | 0.9187 | no: 4.74e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.999 | 1.43 | 3,715 | 239 | 7.69 | 1.128 | no: 3.71e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 1.57 | 3,621 | 241 | 6.86 | 1.186 | no: 3.62e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 0.999 | 2.12 | 2,683 | 246 | 8.64 | 1.588 | no: 2.68e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 0.999 | 2.68 | 2,046 | 241 | 6.86 | 2.02 | no: 2.05e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.999 | 2.62 | 2,025 | 239 | 7.69 | 2.025 | no: 2.03e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.994 | 2.55 | 2,206 | 239 | 1.89 | 2.213 | no: 2.21e+03 queries/s is under 5000 |
| int8 scan | no | 0.953 | 2.47 | 1,749 | 58.5 | 0.391 | 2.381 | no: 1.75e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 2.5 | 1,650 | 292 | 0.39 | 2.433 | no: 1.65e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 2.5 | 1,687 | 292 | 0.39 | 2.45 | no: 1.69e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 3.65 | 1,651 | 246 | 8.64 | 2.711 | no: 1.65e+03 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 15.5 | 244 | 233 | 3.3e-05 | 15.01 | no: 244 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 14.7 | 15.5 |
| int8 scan | 0.955 | 0.953 | 2.31 | 2.47 |
| int8 scan + float32 rerank, oversample=2 | 0.989 | 1.000 | 2.25 | 2.5 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 2.12 | 2.5 |
| binary scan + int8 rerank, oversample=4 | 0.857 | 0.940 | 0.372 | 0.362 |
| binary scan + int8 rerank, oversample=16 | 0.926 | 0.953 | 0.445 | 0.448 |
| binary scan + int8 rerank, oversample=64 | 0.931 | 0.953 | 0.735 | 0.771 |
| binary scan + float32 rerank, oversample=4 | 0.890 | 0.975 | 0.367 | 0.354 |
| binary scan + float32 rerank, oversample=16 | 0.991 | 0.999 | 0.459 | 0.46 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.822 | 0.881 |
| hnswlib HNSW M=16, ef=32 | 0.932 | 0.950 | 0.201 | 0.317 |
| hnswlib HNSW M=16, ef=64 | 0.968 | 0.984 | 0.376 | 0.501 |
| hnswlib HNSW M=16, ef=128 | 0.998 | 0.997 | 0.69 | 0.859 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 1.39 | 1.57 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 0.999 | 2.65 | 2.68 |
| hnswlib HNSW M=32, ef=32 | 0.965 | 0.975 | 0.213 | 0.43 |
| hnswlib HNSW M=32, ef=64 | 0.990 | 0.992 | 0.323 | 0.713 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.998 | 0.67 | 1.22 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 0.999 | 1.3 | 2.12 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 2.55 | 3.65 |
| FAISS HNSW M=16, ef=32 | 0.926 | 0.965 | 0.198 | 0.293 |
| FAISS HNSW M=16, ef=64 | 0.980 | 0.991 | 0.42 | 0.462 |
| FAISS HNSW M=16, ef=128 | 0.996 | 0.997 | 0.701 | 0.809 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.999 | 1.39 | 1.43 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.999 | 2.76 | 2.62 |
| FAISS IVF-Flat, nprobe=2 | 0.475 | 0.597 | 0.303 | 0.225 |
| FAISS IVF-Flat, nprobe=8 | 0.782 | 0.805 | 0.411 | 0.409 |
| FAISS IVF-Flat, nprobe=32 | 0.932 | 0.936 | 1.12 | 0.873 |
| FAISS IVF-Flat, nprobe=128 | 0.988 | 0.994 | 3.41 | 2.55 |
