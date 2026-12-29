# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was too close to call (too_close / not_needed_but_cheaper)
- Pick: hnswlib HNSW M=16, ef=256
  - predicted: recall 0.983, p95 0.19 ms, 20,502 queries/s, 59.7 MB, build 4.92 s
  - measured: recall 0.950, p95 0.447 ms, 9,499 queries/s, 59.7 MB, build 7.32 s
- True best: hnswlib HNSW M=16, ef=128
  - measured: recall 0.901, p95 0.25 ms, 17,475 queries/s, 59.7 MB, build 7.32 s
- Extra cost of the pick: 86.3%

## Conditions

- Data: 100,000 rows x 100 dimensions, cosine (predicted from samples of 2,500, 5,000, 10,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Timing noise on this machine: about 76% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| hnswlib HNSW M=16, ef=128 | yes | 0.901 | 0.25 | 17,475 | 59.7 | 7.32 | 0.1798 | yes |
| FAISS HNSW M=16, ef=128 | yes | 0.906 | 0.302 | 14,342 | 54.4 | 8.67 | 0.2559 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.954 | 0.329 | 10,444 | 72.4 | 11.9 | 0.2733 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.950 | 0.447 | 9,499 | 59.7 | 7.32 | 0.335 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.941 | 0.434 | 9,823 | 41.3 | 1.21 | 0.3468 | yes |
| int8 scan | no | 0.985 | 0.555 | 7,924 | 10.4 | 0.0477 | 0.428 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.523 | 7,303 | 50.4 | 0.037 | 0.4375 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.605 | 7,847 | 50.4 | 0.037 | 0.4601 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.981 | 0.649 | 5,896 | 72.4 | 11.9 | 0.5159 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.952 | 0.648 | 7,273 | 54.4 | 8.67 | 0.5251 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.981 | 0.817 | 5,283 | 59.7 | 7.32 | 0.6187 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.418 | 0.0335 | 144,740 | 41.3 | 1.21 | 0.03445 | no: recall 0.418 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.658 | 0.0569 | 82,769 | 41.3 | 1.21 | 0.05116 | no: recall 0.658 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.745 | 0.0628 | 52,415 | 59.7 | 7.32 | 0.05773 | no: recall 0.745 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.761 | 0.0992 | 47,228 | 54.4 | 8.67 | 0.08165 | no: recall 0.761 is below 0.9 |
| hnswlib HNSW M=32, ef=32 | yes | 0.814 | 0.122 | 31,734 | 72.4 | 11.9 | 0.09938 | no: recall 0.814 is below 0.9 |
| hnswlib HNSW M=16, ef=64 | yes | 0.839 | 0.123 | 30,542 | 59.7 | 7.32 | 0.1006 | no: recall 0.839 is below 0.9 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.827 | 0.133 | 34,082 | 41.3 | 1.21 | 0.1132 | no: recall 0.827 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.844 | 0.173 | 26,534 | 54.4 | 8.67 | 0.1451 | no: recall 0.844 is below 0.9 |
| hnswlib HNSW M=32, ef=64 | yes | 0.897 | 0.18 | 18,797 | 72.4 | 11.9 | 0.1474 | no: recall 0.897 is below 0.9 |
| binary scan + int8 rerank, oversample=4 | no | 0.332 | 0.222 | 19,727 | 12 | 0.093 | 0.1847 | no: recall 0.332 is below 0.9 |
| binary scan + float32 rerank, oversample=4 | no | 0.332 | 0.282 | 19,293 | 41.6 | 0.0446 | 0.2065 | no: recall 0.332 is below 0.9 |
| binary scan + int8 rerank, oversample=16 | no | 0.519 | 0.251 | 14,626 | 12 | 0.093 | 0.2356 | no: recall 0.519 is below 0.9 |
| binary scan + float32 rerank, oversample=16 | no | 0.520 | 0.363 | 14,937 | 41.6 | 0.0446 | 0.2635 | no: recall 0.520 is below 0.9 |
| binary scan + int8 rerank, oversample=64 | no | 0.713 | 0.539 | 7,863 | 12 | 0.093 | 0.4609 | no: recall 0.713 is below 0.9 |
| binary scan + float32 rerank, oversample=64 | no | 0.715 | 0.662 | 7,613 | 41.6 | 0.0446 | 0.5249 | no: recall 0.715 is below 0.9 |
| hnswlib HNSW M=32, ef=512 | yes | 0.996 | 1.2 | 3,083 | 72.4 | 11.9 | 0.9627 | no: 3.08e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.980 | 1.25 | 3,059 | 54.4 | 8.67 | 1.081 | no: 3.06e+03 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 1.77 | 1,818 | 40 | 3.03e-05 | 1.643 | no: 1.82e+03 queries/s is under 5000 |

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
