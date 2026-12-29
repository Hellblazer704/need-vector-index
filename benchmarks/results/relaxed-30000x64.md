# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.996, p95 0.0898 ms, 47,598 queries/s, 2.04 MB, build 0.00977 s
  - measured: recall 0.978, p95 0.105 ms, 46,077 queries/s, 2.04 MB, build 0.00886 s
- True best: int8 scan
  - measured: recall 0.978, p95 0.105 ms, 46,077 queries/s, 2.04 MB, build 0.00886 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 30,000 rows x 64 dimensions, cosine (predicted from samples of 750, 1,500, 3,000)
- Queries: 200, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 20 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.978 | 0.105 | 46,077 | 2.04 | 0.00886 | 0.0003442 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.967 | 0.135 | 28,940 | 2.28 | 0.0204 | 0.0004062 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.978 | 0.393 | 12,452 | 2.28 | 0.0204 | 0.0006167 | yes |
| FAISS IVF-Flat, nprobe=8 | yes | 1.000 | 0.0255 | 257,796 | 8.1 | 0.187 | 0.001045 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 1.000 | 0.0411 | 129,281 | 8.1 | 0.187 | 0.00106 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.987 | 0.133 | 29,772 | 7.92 | 0.0111 | 0.001109 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 1.000 | 0.109 | 43,050 | 8.1 | 0.187 | 0.001114 | yes |
| exact float32 scan | no | 1.000 | 0.18 | 20,765 | 7.68 | 3.32e-05 | 0.001124 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.122 | 45,567 | 9.72 | 0.00852 | 0.001304 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.113 | 38,212 | 9.72 | 0.00852 | 0.001307 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.428 | 12,199 | 7.92 | 0.0111 | 0.001326 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.998 | 0.033 | 168,740 | 12 | 1.08 | 0.001579 | yes |
| FAISS HNSW M=16, ef=64 | yes | 1.000 | 0.0568 | 90,418 | 12 | 1.08 | 0.0016 | yes |
| FAISS HNSW M=16, ef=128 | yes | 1.000 | 0.105 | 42,032 | 12 | 1.08 | 0.001644 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.996 | 0.0209 | 157,790 | 13.6 | 0.909 | 0.001755 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 1.000 | 0.0345 | 107,934 | 13.6 | 0.909 | 0.001768 | yes |
| FAISS HNSW M=16, ef=256 | yes | 1.000 | 0.302 | 17,231 | 12 | 1.08 | 0.001781 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 1.000 | 0.065 | 63,924 | 13.6 | 0.909 | 0.001791 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 0.143 | 31,359 | 13.6 | 0.909 | 0.001852 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 0.253 | 15,649 | 13.6 | 0.909 | 0.001953 | yes |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 0.686 | 6,652 | 12 | 1.08 | 0.002133 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.996 | 0.0292 | 115,862 | 17.4 | 1.09 | 0.00225 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 1.000 | 0.0575 | 73,364 | 17.4 | 1.09 | 0.002271 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 0.101 | 45,491 | 17.4 | 1.09 | 0.002299 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 0.209 | 22,855 | 17.4 | 1.09 | 0.002396 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 0.371 | 11,906 | 17.4 | 1.09 | 0.002524 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.591 | 0.0911 | 49,119 | 2.28 | 0.0204 | 0.000359 | no: recall 0.591 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.864 | 0.0184 | 330,777 | 8.1 | 0.187 | 0.001043 | no: recall 0.864 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.591 | 0.0733 | 50,837 | 7.92 | 0.0111 | 0.00106 | no: recall 0.591 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.303 | 0.18 |
| int8 scan | 0.996 | 0.978 | 0.0898 | 0.105 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.0815 | 0.122 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.123 | 0.113 |
| binary scan + int8 rerank, oversample=4 | 0.570 | 0.591 | 0.0792 | 0.0911 |
| binary scan + int8 rerank, oversample=16 | 0.955 | 0.967 | 0.143 | 0.135 |
| binary scan + int8 rerank, oversample=64 | 0.970 | 0.978 | 0.307 | 0.393 |
| binary scan + float32 rerank, oversample=4 | 0.575 | 0.591 | 0.0696 | 0.0733 |
| binary scan + float32 rerank, oversample=16 | 0.985 | 0.987 | 0.124 | 0.133 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.311 | 0.428 |
| hnswlib HNSW M=16, ef=32 | 1.000 | 0.996 | 0.022 | 0.0209 |
| hnswlib HNSW M=16, ef=64 | 1.000 | 1.000 | 0.0538 | 0.0345 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 1.000 | 0.104 | 0.065 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 0.376 | 0.143 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 0.629 | 0.253 |
| hnswlib HNSW M=32, ef=32 | 1.000 | 0.996 | 0.0583 | 0.0292 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 1.000 | 0.061 | 0.0575 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 0.161 | 0.101 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 0.256 | 0.209 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 0.428 | 0.371 |
| FAISS HNSW M=16, ef=32 | 0.999 | 0.998 | 0.0438 | 0.033 |
| FAISS HNSW M=16, ef=64 | 0.995 | 1.000 | 0.0823 | 0.0568 |
| FAISS HNSW M=16, ef=128 | 1.000 | 1.000 | 0.116 | 0.105 |
| FAISS HNSW M=16, ef=256 | 1.000 | 1.000 | 0.374 | 0.302 |
| FAISS HNSW M=16, ef=512 | 1.000 | 1.000 | 0.652 | 0.686 |
| FAISS IVF-Flat, nprobe=2 | 0.988 | 0.864 | 0.0158 | 0.0184 |
| FAISS IVF-Flat, nprobe=8 | 0.998 | 1.000 | 0.0527 | 0.0255 |
| FAISS IVF-Flat, nprobe=32 | 0.995 | 1.000 | 0.0228 | 0.0411 |
| FAISS IVF-Flat, nprobe=128 | 1.000 | 1.000 | 0.0862 | 0.109 |
