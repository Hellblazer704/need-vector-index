# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.973, p95 0.0059 ms, 495,651 queries/s, 2.64 MB, build 0.0125 s
  - measured: recall 0.990, p95 0.0097 ms, 486,031 queries/s, 2.64 MB, build 0.0122 s
- True best: int8 scan
  - measured: recall 0.990, p95 0.0097 ms, 486,031 queries/s, 2.64 MB, build 0.0122 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 20,000 rows x 128 dimensions, cosine (predicted from samples of 500, 1,000, 2,000)
- Queries: 200, of which 200 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 0.25 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 50 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.990 | 0.0097 | 486,031 | 2.64 | 0.0122 | 0.0007578 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.988 | 0.0252 | 160,876 | 2.96 | 0.0229 | 0.001486 | yes |
| exact float32 scan | no | 1.000 | 0.0067 | 428,884 | 10.2 | 1.99e-05 | 0.001577 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.990 | 0.0298 | 150,068 | 2.96 | 0.0229 | 0.001735 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.009 | 385,267 | 12.9 | 0.0128 | 0.002025 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.998 | 0.0223 | 162,931 | 10.6 | 0.0132 | 0.002342 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.0229 | 154,446 | 10.6 | 0.0132 | 0.002358 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.0195 | 296,453 | 12.9 | 0.0128 | 0.00236 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.972 | 0.0844 | 63,879 | 10.7 | 0.128 | 0.004677 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.735 | 0.0119 | 268,315 | 2.96 | 0.0229 | 0.0009249 | no: recall 0.735 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.735 | 0.0136 | 236,321 | 10.6 | 0.0132 | 0.001909 | no: recall 0.735 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.099 | 0.0246 | 271,565 | 10.7 | 0.128 | 0.002495 | no: recall 0.099 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.270 | 0.026 | 211,157 | 10.7 | 0.128 | 0.002558 | no: recall 0.270 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.652 | 0.0355 | 149,692 | 10.7 | 0.128 | 0.003001 | no: recall 0.652 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.270 | 0.0572 | 117,057 | 13.1 | 0.811 | 0.004016 | no: recall 0.270 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.394 | 0.127 | 69,382 | 13.1 | 0.811 | 0.00639 | no: recall 0.394 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.570 | 0.158 | 32,518 | 13.1 | 0.811 | 0.008189 | no: recall 0.570 is below 0.95 |
| FAISS HNSW M=16, ef=256 | yes | 0.758 | 0.44 | 14,250 | 13.1 | 0.811 | 0.01704 | no: recall 0.758 is below 0.95; p95 0.44 ms is over 0.25 ms |
| FAISS HNSW M=16, ef=512 | yes | 0.900 | 0.928 | 5,459 | 13.1 | 0.811 | 0.03638 | no: recall 0.900 is below 0.95; p95 0.928 ms is over 0.25 ms |
| hnswlib HNSW M=16, ef=32 | yes | 1.000 | 1.56 | 3,592 | 14.2 | 0.721 | 0.05778 | no: p95 1.56 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=32 | yes | 1.000 | 1.93 | 2,750 | 16.7 | 0.918 | 0.07269 | no: p95 1.93 ms is over 0.25 ms |
| hnswlib HNSW M=16, ef=64 | yes | 1.000 | 2.73 | 2,132 | 14.2 | 0.721 | 0.09224 | no: p95 2.73 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=64 | yes | 1.000 | 3.15 | 1,851 | 16.7 | 0.918 | 0.1121 | no: p95 3.15 ms is over 0.25 ms |
| hnswlib HNSW M=16, ef=128 | yes | 1.000 | 3.64 | 1,392 | 14.2 | 0.721 | 0.1424 | no: p95 3.64 ms is over 0.25 ms |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 4.09 | 1,134 | 14.2 | 0.721 | 0.1693 | no: p95 4.09 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 4.42 | 1,181 | 16.7 | 0.918 | 0.1747 | no: p95 4.42 ms is over 0.25 ms |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 4.53 | 1,122 | 14.2 | 0.721 | 0.1779 | no: p95 4.53 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 5.39 | 931 | 16.7 | 0.918 | 0.2163 | no: p95 5.39 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 6.13 | 891 | 16.7 | 0.918 | 0.2335 | no: p95 6.13 ms is over 0.25 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.0061 | 0.0067 |
| int8 scan | 0.973 | 0.990 | 0.0059 | 0.0097 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.009 | 0.009 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.0132 | 0.0195 |
| binary scan + int8 rerank, oversample=4 | 0.650 | 0.735 | 0.0114 | 0.0119 |
| binary scan + int8 rerank, oversample=16 | 0.973 | 0.988 | 0.0191 | 0.0252 |
| binary scan + int8 rerank, oversample=64 | 0.973 | 0.990 | 0.024 | 0.0298 |
| binary scan + float32 rerank, oversample=4 | 0.650 | 0.735 | 0.0177 | 0.0136 |
| binary scan + float32 rerank, oversample=16 | 0.995 | 0.998 | 0.0215 | 0.0223 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.0247 | 0.0229 |
| hnswlib HNSW M=16, ef=32 | 1.000 | 1.000 | 2.27 | 1.56 |
| hnswlib HNSW M=16, ef=64 | 1.000 | 1.000 | 2.45 | 2.73 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 1.000 | 2.4 | 3.64 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 2.12 | 4.53 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 2.93 | 4.09 |
| hnswlib HNSW M=32, ef=32 | 1.000 | 1.000 | 2.65 | 1.93 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 1.000 | 2.71 | 3.15 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 2.7 | 4.42 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 2.8 | 6.13 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 2.95 | 5.39 |
| FAISS HNSW M=16, ef=32 | 0.056 | 0.270 | 0.0394 | 0.0572 |
| FAISS HNSW M=16, ef=64 | 0.124 | 0.394 | 0.148 | 0.127 |
| FAISS HNSW M=16, ef=128 | 0.306 | 0.570 | 0.29 | 0.158 |
| FAISS HNSW M=16, ef=256 | 0.721 | 0.758 | 0.342 | 0.44 |
| FAISS HNSW M=16, ef=512 | 0.978 | 0.900 | 0.49 | 0.928 |
| FAISS IVF-Flat, nprobe=2 | 0.009 | 0.099 | 0.0167 | 0.0246 |
| FAISS IVF-Flat, nprobe=8 | 0.031 | 0.270 | 0.0481 | 0.026 |
| FAISS IVF-Flat, nprobe=32 | 0.249 | 0.652 | 0.0476 | 0.0355 |
| FAISS IVF-Flat, nprobe=128 | 1.000 | 0.972 | 0.0843 | 0.0844 |
