# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.976, p95 1.21 ms, 5,587 queries/s, 10.4 MB, build 0.0504 s
  - measured: recall 0.985, p95 0.802 ms, 5,323 queries/s, 10.4 MB, build 0.0528 s
- True best: int8 scan
  - measured: recall 0.985, p95 0.802 ms, 5,323 queries/s, 10.4 MB, build 0.0528 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 100,000 rows x 100 dimensions, cosine (predicted from samples of 2,500, 5,000, 10,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.985 | 0.802 | 5,323 | 10.4 | 0.0528 | 0.001815 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.782 | 7,099 | 50.4 | 0.0764 | 0.006844 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.913 | 7,366 | 50.4 | 0.0764 | 0.006877 | yes |
| exact float32 scan | no | 1.000 | 3.29 | 1,493 | 40 | 2.65e-05 | 0.007325 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.958 | 1.22 | 6,499 | 54.4 | 10.9 | 0.008121 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.952 | 0.567 | 8,606 | 59.7 | 10.4 | 0.00833 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.982 | 1.15 | 3,951 | 59.7 | 10.4 | 0.008753 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.986 | 2.24 | 3,160 | 54.4 | 10.9 | 0.008754 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.956 | 0.714 | 8,902 | 72.4 | 16.4 | 0.01025 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.989 | 0.89 | 4,482 | 72.4 | 16.4 | 0.01038 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.998 | 2.03 | 2,572 | 72.4 | 16.4 | 0.01108 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.309 | 0.334 | 15,597 | 12 | 0.161 | 0.001728 | no: recall 0.309 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.495 | 0.396 | 13,745 | 12 | 0.161 | 0.001789 | no: recall 0.495 is below 0.95 |
| binary scan + int8 rerank, oversample=64 | no | 0.703 | 0.638 | 7,444 | 12 | 0.161 | 0.00201 | no: recall 0.703 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.420 | 0.0334 | 152,312 | 41.3 | 1.19 | 0.005292 | no: recall 0.420 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.664 | 0.058 | 75,719 | 41.3 | 1.19 | 0.00531 | no: recall 0.664 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.837 | 0.165 | 27,829 | 41.3 | 1.19 | 0.005387 | no: recall 0.837 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.309 | 0.263 | 16,786 | 41.6 | 0.0473 | 0.005435 | no: recall 0.309 is below 0.95 |
| binary scan + float32 rerank, oversample=16 | no | 0.495 | 0.328 | 13,226 | 41.6 | 0.0473 | 0.005472 | no: recall 0.495 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.938 | 0.608 | 8,588 | 41.3 | 1.19 | 0.005706 | no: recall 0.938 is below 0.95 |
| binary scan + float32 rerank, oversample=64 | no | 0.705 | 0.628 | 7,332 | 41.6 | 0.0473 | 0.005755 | no: recall 0.705 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.778 | 0.136 | 39,292 | 54.4 | 10.9 | 0.007395 | no: recall 0.778 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.850 | 0.318 | 21,333 | 54.4 | 10.9 | 0.007503 | no: recall 0.850 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.914 | 0.502 | 11,501 | 54.4 | 10.9 | 0.007629 | no: recall 0.914 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.770 | 0.111 | 40,058 | 59.7 | 10.4 | 0.007998 | no: recall 0.770 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.848 | 0.172 | 25,456 | 59.7 | 10.4 | 0.008044 | no: recall 0.848 is below 0.95 |
| hnswlib HNSW M=16, ef=128 | yes | 0.906 | 0.31 | 14,608 | 59.7 | 10.4 | 0.008154 | no: recall 0.906 is below 0.95 |
| hnswlib HNSW M=32, ef=32 | yes | 0.850 | 0.244 | 25,858 | 72.4 | 16.4 | 0.009934 | no: recall 0.850 is below 0.95 |
| hnswlib HNSW M=32, ef=64 | yes | 0.909 | 0.339 | 15,149 | 72.4 | 16.4 | 0.01004 | no: recall 0.909 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 3.69 | 3.29 |
| int8 scan | 0.976 | 0.985 | 1.21 | 0.802 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 1.12 | 0.913 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 1.13 | 0.782 |
| binary scan + int8 rerank, oversample=4 | 0.250 | 0.309 | 0.324 | 0.334 |
| binary scan + int8 rerank, oversample=16 | 0.383 | 0.495 | 0.557 | 0.396 |
| binary scan + int8 rerank, oversample=64 | 0.425 | 0.703 | 1.16 | 0.638 |
| binary scan + float32 rerank, oversample=4 | 0.257 | 0.309 | 0.367 | 0.263 |
| binary scan + float32 rerank, oversample=16 | 0.382 | 0.495 | 0.649 | 0.328 |
| binary scan + float32 rerank, oversample=64 | 0.405 | 0.705 | 1.08 | 0.628 |
| hnswlib HNSW M=16, ef=32 | 0.654 | 0.770 | 0.0673 | 0.111 |
| hnswlib HNSW M=16, ef=64 | 0.695 | 0.848 | 0.207 | 0.172 |
| hnswlib HNSW M=16, ef=128 | 0.804 | 0.906 | 0.27 | 0.31 |
| hnswlib HNSW M=16, ef=256 | 0.960 | 0.952 | 0.615 | 0.567 |
| hnswlib HNSW M=16, ef=512 | 0.997 | 0.982 | 1.56 | 1.15 |
| hnswlib HNSW M=32, ef=32 | 0.714 | 0.850 | 0.0751 | 0.244 |
| hnswlib HNSW M=32, ef=64 | 0.755 | 0.909 | 0.157 | 0.339 |
| hnswlib HNSW M=32, ef=128 | 0.951 | 0.956 | 0.414 | 0.714 |
| hnswlib HNSW M=32, ef=256 | 0.997 | 0.989 | 0.921 | 0.89 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.998 | 4.39 | 2.03 |
| FAISS HNSW M=16, ef=32 | 0.696 | 0.778 | 0.0985 | 0.136 |
| FAISS HNSW M=16, ef=64 | 0.704 | 0.850 | 0.171 | 0.318 |
| FAISS HNSW M=16, ef=128 | 0.827 | 0.914 | 0.285 | 0.502 |
| FAISS HNSW M=16, ef=256 | 0.963 | 0.958 | 0.953 | 1.22 |
| FAISS HNSW M=16, ef=512 | 0.997 | 0.986 | 2.26 | 2.24 |
| FAISS IVF-Flat, nprobe=2 | 0.287 | 0.420 | 0.0648 | 0.0334 |
| FAISS IVF-Flat, nprobe=8 | 0.497 | 0.664 | 0.104 | 0.058 |
| FAISS IVF-Flat, nprobe=32 | 0.725 | 0.837 | 0.358 | 0.165 |
| FAISS IVF-Flat, nprobe=128 | 0.898 | 0.938 | 0.996 | 0.608 |
