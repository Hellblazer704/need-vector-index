# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed_but_cheaper)
- Pick: binary scan + float32 rerank, oversample=4
  - predicted: recall 0.947, p95 0.388 ms, 9,819 queries/s, 241 MB, build 0.286 s
  - measured: recall 0.968, p95 0.389 ms, 11,046 queries/s, 241 MB, build 0.292 s
- True best: hnswlib HNSW M=16, ef=32
  - measured: recall 0.958, p95 0.357 ms, 16,733 queries/s, 241 MB, build 8.2 s
- Extra cost of the pick: 32.5%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 33% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| hnswlib HNSW M=16, ef=32 | yes | 0.958 | 0.357 | 16,733 | 241 | 8.2 | 0.2977 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.956 | 0.433 | 10,682 | 239 | 17.9 | 0.3691 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.929 | 0.385 | 9,669 | 65.8 | 0.688 | 0.3692 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.968 | 0.389 | 11,046 | 241 | 0.292 | 0.3943 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.944 | 0.489 | 8,106 | 65.8 | 0.688 | 0.4646 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 0.985 | 0.581 | 9,403 | 241 | 8.2 | 0.4882 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.998 | 0.52 | 7,342 | 241 | 0.292 | 0.5186 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.974 | 0.754 | 6,453 | 246 | 13.1 | 0.6001 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.640 | 0.288 | 45,210 | 239 | 2.61 | 0.2659 | no: recall 0.640 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.834 | 0.538 | 10,242 | 239 | 2.61 | 0.455 | no: recall 0.834 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.985 | 0.733 | 4,311 | 239 | 17.9 | 0.6143 | no: 4.31e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=64 | no | 0.945 | 0.872 | 4,638 | 65.8 | 0.688 | 0.8267 | no: 4.64e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.995 | 1.04 | 4,832 | 241 | 8.2 | 0.8501 | no: 4.83e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.962 | 4,122 | 241 | 0.292 | 0.9319 | no: 4.12e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.992 | 1.27 | 2,866 | 246 | 13.1 | 0.9749 | no: 2.87e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=128 | yes | 0.995 | 1.3 | 3,552 | 239 | 17.9 | 1.074 | no: 3.55e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.947 | 1.34 | 4,219 | 239 | 2.61 | 1.09 | no: 4.22e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.998 | 1.85 | 2,890 | 241 | 8.2 | 1.508 | no: 2.89e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 2.06 | 1,521 | 246 | 13.1 | 1.624 | no: 1.52e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.998 | 2.29 | 1,323 | 239 | 17.9 | 1.888 | no: 1.32e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 3.63 | 1,202 | 246 | 13.1 | 2.815 | no: 1.2e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 3.51 | 1,553 | 241 | 8.2 | 2.851 | no: 1.55e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.999 | 4.56 | 760 | 239 | 17.9 | 3.597 | no: 760 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.989 | 4.28 | 710 | 239 | 2.61 | 3.715 | no: 710 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 5.18 | 1,405 | 292 | 0.401 | 4.824 | no: 1.41e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 6.11 | 627 | 246 | 13.1 | 4.826 | no: 627 queries/s is under 5000 |
| int8 scan | no | 0.945 | 5.58 | 546 | 58.5 | 0.396 | 5.13 | no: 546 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 5.63 | 1,446 | 292 | 0.401 | 5.206 | no: 1.45e+03 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 18.2 | 224 | 233 | 3.78e-05 | 17.43 | no: 224 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 19.1 | 18.2 |
| int8 scan | 0.958 | 0.945 | 5.78 | 5.58 |
| int8 scan + float32 rerank, oversample=2 | 0.990 | 1.000 | 7.3 | 5.63 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 5.66 | 5.18 |
| binary scan + int8 rerank, oversample=4 | 0.895 | 0.929 | 0.402 | 0.385 |
| binary scan + int8 rerank, oversample=16 | 0.934 | 0.944 | 0.465 | 0.489 |
| binary scan + int8 rerank, oversample=64 | 0.935 | 0.945 | 0.846 | 0.872 |
| binary scan + float32 rerank, oversample=4 | 0.947 | 0.968 | 0.388 | 0.389 |
| binary scan + float32 rerank, oversample=16 | 0.996 | 0.998 | 0.489 | 0.52 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.975 | 0.962 |
| hnswlib HNSW M=16, ef=32 | 0.966 | 0.958 | 0.438 | 0.357 |
| hnswlib HNSW M=16, ef=64 | 0.995 | 0.985 | 0.716 | 0.581 |
| hnswlib HNSW M=16, ef=128 | 0.999 | 0.995 | 1.23 | 1.04 |
| hnswlib HNSW M=16, ef=256 | 0.999 | 0.998 | 2.13 | 1.85 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 3.68 | 3.51 |
| hnswlib HNSW M=32, ef=32 | 0.972 | 0.974 | 0.685 | 0.754 |
| hnswlib HNSW M=32, ef=64 | 0.998 | 0.992 | 1.13 | 1.27 |
| hnswlib HNSW M=32, ef=128 | 0.998 | 0.998 | 1.83 | 2.06 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 3.05 | 3.63 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 4.68 | 6.11 |
| FAISS HNSW M=16, ef=32 | 0.962 | 0.956 | 0.464 | 0.433 |
| FAISS HNSW M=16, ef=64 | 0.997 | 0.985 | 0.841 | 0.733 |
| FAISS HNSW M=16, ef=128 | 0.999 | 0.995 | 1.45 | 1.3 |
| FAISS HNSW M=16, ef=256 | 1.000 | 0.998 | 2.26 | 2.29 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.999 | 4.14 | 4.56 |
| FAISS IVF-Flat, nprobe=2 | 0.495 | 0.640 | 0.327 | 0.288 |
| FAISS IVF-Flat, nprobe=8 | 0.748 | 0.834 | 0.571 | 0.538 |
| FAISS IVF-Flat, nprobe=32 | 0.902 | 0.947 | 1.5 | 1.34 |
| FAISS IVF-Flat, nprobe=128 | 0.983 | 0.989 | 4.96 | 4.28 |
