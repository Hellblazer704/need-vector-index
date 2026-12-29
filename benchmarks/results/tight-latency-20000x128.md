# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed_but_cheaper / not_needed_but_cheaper)
- Pick: FAISS IVF-Flat, nprobe=8
  - predicted: recall 0.964, p95 0.0167 ms, 378,602 queries/s, 10.7 MB, build 0.116 s
  - measured: recall 1.000, p95 0.0369 ms, 173,043 queries/s, 10.7 MB, build 0.128 s
- True best: FAISS IVF-Flat, nprobe=8
  - measured: recall 1.000, p95 0.0369 ms, 173,043 queries/s, 10.7 MB, build 0.128 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 20,000 rows x 128 dimensions, cosine (predicted from samples of 500, 1,000, 2,000)
- Queries: 200, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 0.25 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 50 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS IVF-Flat, nprobe=8 | yes | 1.000 | 0.0369 | 173,043 | 10.7 | 0.128 | 0.00294 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 1.000 | 0.0423 | 108,297 | 14.2 | 0.692 | 0.00345 | yes |
| int8 scan | no | 0.975 | 0.073 | 50,592 | 2.64 | 0.0108 | 0.003474 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 1.000 | 0.0421 | 84,486 | 14.2 | 0.692 | 0.003595 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.998 | 0.0471 | 131,643 | 13.1 | 0.88 | 0.003599 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 1.000 | 0.0414 | 94,727 | 16.7 | 0.897 | 0.003891 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 1.000 | 0.0653 | 86,263 | 10.7 | 0.128 | 0.004042 | yes |
| FAISS HNSW M=16, ef=64 | yes | 1.000 | 0.0716 | 71,085 | 13.1 | 0.88 | 0.004799 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 1.000 | 0.0641 | 58,453 | 16.7 | 0.897 | 0.004928 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 1.000 | 0.0731 | 45,513 | 14.2 | 0.692 | 0.005054 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.0953 | 34,828 | 12.9 | 0.0109 | 0.005822 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.975 | 0.127 | 31,533 | 2.96 | 0.0232 | 0.006162 | yes |
| binary scan + float32 rerank, oversample=16 | no | 1.000 | 0.118 | 30,135 | 10.6 | 0.0139 | 0.006764 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.129 | 44,351 | 12.9 | 0.0109 | 0.006894 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 0.119 | 30,669 | 16.7 | 0.897 | 0.007259 | yes |
| FAISS HNSW M=16, ef=128 | yes | 1.000 | 0.153 | 34,857 | 13.1 | 0.88 | 0.007818 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 1.000 | 0.16 | 27,203 | 10.7 | 0.128 | 0.00802 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 0.223 | 21,271 | 14.2 | 0.692 | 0.01039 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.921 | 0.022 | 255,503 | 10.7 | 0.128 | 0.002315 | no: recall 0.921 is below 0.95 |
| binary scan + int8 rerank, oversample=4 | no | 0.710 | 0.0622 | 58,571 | 2.96 | 0.0232 | 0.003288 | no: recall 0.710 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.711 | 0.0791 | 58,475 | 10.6 | 0.0139 | 0.004185 | no: recall 0.711 is below 0.95 |
| exact float32 scan | no | 1.000 | 0.259 | 16,077 | 10.2 | 2.62e-05 | 0.01236 | no: p95 0.259 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 0.347 | 14,569 | 16.7 | 0.897 | 0.01517 | no: p95 0.347 ms is over 0.25 ms |
| binary scan + int8 rerank, oversample=64 | no | 0.975 | 0.375 | 12,969 | 2.96 | 0.0232 | 0.0153 | no: p95 0.375 ms is over 0.25 ms |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.33 | 12,199 | 10.6 | 0.0139 | 0.01537 | no: p95 0.33 ms is over 0.25 ms |
| FAISS HNSW M=16, ef=256 | yes | 1.000 | 0.354 | 14,304 | 13.1 | 0.88 | 0.01541 | no: p95 0.354 ms is over 0.25 ms |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 0.403 | 12,797 | 14.2 | 0.692 | 0.01739 | no: p95 0.403 ms is over 0.25 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 0.587 | 8,635 | 16.7 | 0.897 | 0.02434 | no: p95 0.587 ms is over 0.25 ms |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 0.934 | 5,923 | 13.1 | 0.88 | 0.03665 | no: p95 0.934 ms is over 0.25 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.259 | 0.259 |
| int8 scan | 0.996 | 0.975 | 0.0988 | 0.073 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.105 | 0.129 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.11 | 0.0953 |
| binary scan + int8 rerank, oversample=4 | 0.685 | 0.710 | 0.105 | 0.0622 |
| binary scan + int8 rerank, oversample=16 | 0.966 | 0.975 | 0.145 | 0.127 |
| binary scan + int8 rerank, oversample=64 | 0.980 | 0.975 | 0.371 | 0.375 |
| binary scan + float32 rerank, oversample=4 | 0.700 | 0.711 | 0.0847 | 0.0791 |
| binary scan + float32 rerank, oversample=16 | 0.969 | 1.000 | 0.131 | 0.118 |
| binary scan + float32 rerank, oversample=64 | 0.973 | 1.000 | 0.381 | 0.33 |
| hnswlib HNSW M=16, ef=32 | 0.999 | 1.000 | 0.0223 | 0.0423 |
| hnswlib HNSW M=16, ef=64 | 0.995 | 1.000 | 0.0588 | 0.0421 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 1.000 | 0.0853 | 0.0731 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 0.114 | 0.223 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 0.389 | 0.403 |
| hnswlib HNSW M=32, ef=32 | 0.999 | 1.000 | 0.0791 | 0.0414 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 1.000 | 0.0868 | 0.0641 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 0.128 | 0.119 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 1.14 | 0.347 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 1.38 | 0.587 |
| FAISS HNSW M=16, ef=32 | 0.998 | 0.998 | 0.0328 | 0.0471 |
| FAISS HNSW M=16, ef=64 | 1.000 | 1.000 | 0.1 | 0.0716 |
| FAISS HNSW M=16, ef=128 | 1.000 | 1.000 | 0.111 | 0.153 |
| FAISS HNSW M=16, ef=256 | 1.000 | 1.000 | 0.265 | 0.354 |
| FAISS HNSW M=16, ef=512 | 1.000 | 1.000 | 0.834 | 0.934 |
| FAISS IVF-Flat, nprobe=2 | 0.920 | 0.921 | 0.01 | 0.022 |
| FAISS IVF-Flat, nprobe=8 | 0.964 | 1.000 | 0.0167 | 0.0369 |
| FAISS IVF-Flat, nprobe=32 | 0.968 | 1.000 | 0.103 | 0.0653 |
| FAISS IVF-Flat, nprobe=128 | 1.000 | 1.000 | 0.21 | 0.16 |
