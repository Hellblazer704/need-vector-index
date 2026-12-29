# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.989, p95 0.44 ms, 8,062 queries/s, 10.4 MB, build 0.038 s
  - measured: recall 0.985, p95 0.555 ms, 7,924 queries/s, 10.4 MB, build 0.0477 s
- True best: int8 scan
  - measured: recall 0.985, p95 0.555 ms, 7,924 queries/s, 10.4 MB, build 0.0477 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 100,000 rows x 100 dimensions, cosine (predicted from samples of 2,500, 5,000, 10,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 76% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.985 | 0.555 | 7,924 | 10.4 | 0.0477 | 0.001727 | yes |
| exact float32 scan | no | 1.000 | 1.77 | 1,818 | 40 | 3.03e-05 | 0.006638 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.523 | 7,303 | 50.4 | 0.037 | 0.006732 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.605 | 7,847 | 50.4 | 0.037 | 0.006754 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.952 | 0.648 | 7,273 | 54.4 | 8.67 | 0.007708 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.950 | 0.447 | 9,499 | 59.7 | 7.32 | 0.008109 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.980 | 1.25 | 3,059 | 54.4 | 8.67 | 0.008264 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.981 | 0.817 | 5,283 | 59.7 | 7.32 | 0.008392 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.954 | 0.329 | 10,444 | 72.4 | 11.9 | 0.009846 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.981 | 0.649 | 5,896 | 72.4 | 11.9 | 0.01009 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.996 | 1.2 | 3,083 | 72.4 | 11.9 | 0.01054 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.332 | 0.222 | 19,727 | 12 | 0.093 | 0.001684 | no: recall 0.332 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.519 | 0.251 | 14,626 | 12 | 0.093 | 0.001735 | no: recall 0.519 is below 0.95 |
| binary scan + int8 rerank, oversample=64 | no | 0.713 | 0.539 | 7,863 | 12 | 0.093 | 0.001961 | no: recall 0.713 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.418 | 0.0335 | 144,740 | 41.3 | 1.21 | 0.005277 | no: recall 0.418 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.658 | 0.0569 | 82,769 | 41.3 | 1.21 | 0.005294 | no: recall 0.658 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.827 | 0.133 | 34,082 | 41.3 | 1.21 | 0.005356 | no: recall 0.827 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.332 | 0.282 | 19,293 | 41.6 | 0.0446 | 0.005402 | no: recall 0.332 is below 0.95 |
| binary scan + float32 rerank, oversample=16 | no | 0.520 | 0.363 | 14,937 | 41.6 | 0.0446 | 0.005459 | no: recall 0.520 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.941 | 0.434 | 9,823 | 41.3 | 1.21 | 0.00559 | no: recall 0.941 is below 0.95 |
| binary scan + float32 rerank, oversample=64 | no | 0.715 | 0.662 | 7,613 | 41.6 | 0.0446 | 0.00572 | no: recall 0.715 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.761 | 0.0992 | 47,228 | 54.4 | 8.67 | 0.007265 | no: recall 0.761 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.844 | 0.173 | 26,534 | 54.4 | 8.67 | 0.007328 | no: recall 0.844 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.906 | 0.302 | 14,342 | 54.4 | 8.67 | 0.007439 | no: recall 0.906 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.745 | 0.0628 | 52,415 | 59.7 | 7.32 | 0.007831 | no: recall 0.745 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.839 | 0.123 | 30,542 | 59.7 | 7.32 | 0.007874 | no: recall 0.839 is below 0.95 |
| hnswlib HNSW M=16, ef=128 | yes | 0.901 | 0.25 | 17,475 | 59.7 | 7.32 | 0.007953 | no: recall 0.901 is below 0.95 |
| hnswlib HNSW M=32, ef=32 | yes | 0.814 | 0.122 | 31,734 | 72.4 | 11.9 | 0.009672 | no: recall 0.814 is below 0.95 |
| hnswlib HNSW M=32, ef=64 | yes | 0.897 | 0.18 | 18,797 | 72.4 | 11.9 | 0.00972 | no: recall 0.897 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 2.01 | 1.77 |
| int8 scan | 0.989 | 0.985 | 0.44 | 0.555 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.616 | 0.605 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.659 | 0.523 |
| binary scan + int8 rerank, oversample=4 | 0.276 | 0.332 | 0.209 | 0.222 |
| binary scan + int8 rerank, oversample=16 | 0.410 | 0.519 | 0.308 | 0.251 |
| binary scan + int8 rerank, oversample=64 | 0.502 | 0.713 | 0.46 | 0.539 |
| binary scan + float32 rerank, oversample=4 | 0.276 | 0.332 | 0.193 | 0.282 |
| binary scan + float32 rerank, oversample=16 | 0.408 | 0.520 | 0.326 | 0.363 |
| binary scan + float32 rerank, oversample=64 | 0.469 | 0.715 | 0.505 | 0.662 |
| hnswlib HNSW M=16, ef=32 | 0.733 | 0.745 | 0.0222 | 0.0628 |
| hnswlib HNSW M=16, ef=64 | 0.808 | 0.839 | 0.049 | 0.123 |
| hnswlib HNSW M=16, ef=128 | 0.935 | 0.901 | 0.0905 | 0.25 |
| hnswlib HNSW M=16, ef=256 | 0.983 | 0.950 | 0.19 | 0.447 |
| hnswlib HNSW M=16, ef=512 | 0.996 | 0.981 | 0.612 | 0.817 |
| hnswlib HNSW M=32, ef=32 | 0.848 | 0.814 | 0.0518 | 0.122 |
| hnswlib HNSW M=32, ef=64 | 0.924 | 0.897 | 0.101 | 0.18 |
| hnswlib HNSW M=32, ef=128 | 0.974 | 0.954 | 0.212 | 0.329 |
| hnswlib HNSW M=32, ef=256 | 0.997 | 0.981 | 0.635 | 0.649 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.996 | 1.07 | 1.2 |
| FAISS HNSW M=16, ef=32 | 0.747 | 0.761 | 0.0424 | 0.0992 |
| FAISS HNSW M=16, ef=64 | 0.849 | 0.844 | 0.0648 | 0.173 |
| FAISS HNSW M=16, ef=128 | 0.937 | 0.906 | 0.144 | 0.302 |
| FAISS HNSW M=16, ef=256 | 0.984 | 0.952 | 0.357 | 0.648 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.980 | 0.976 | 1.25 |
| FAISS IVF-Flat, nprobe=2 | 0.272 | 0.418 | 0.0361 | 0.0335 |
| FAISS IVF-Flat, nprobe=8 | 0.503 | 0.658 | 0.0652 | 0.0569 |
| FAISS IVF-Flat, nprobe=32 | 0.703 | 0.827 | 0.175 | 0.133 |
| FAISS IVF-Flat, nprobe=128 | 0.897 | 0.941 | 0.565 | 0.434 |
