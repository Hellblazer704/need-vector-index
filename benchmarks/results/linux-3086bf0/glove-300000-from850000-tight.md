# MISS: the sample-based pick fails the targets at full size.

- Index needed? The sample's answer was right (needed / needed)
- Pick: hnswlib HNSW M=32, ef=256
  - predicted: recall 0.982, p95 0.866 ms, 5,345 queries/s, 217 MB, build 33.6 s
  - measured: recall 0.961, p95 1.17 ms, 4,409 queries/s, 217 MB, build 42.1 s
  - fails: p95 1.17 ms is over 1 ms
- True best: FAISS HNSW M=16, ef=256
  - measured: recall 0.916, p95 0.643 ms, 8,883 queries/s, 163 MB, build 25.8 s

## Conditions

- Data: 300,000 rows x 100 dimensions, cosine (predicted from samples of 7,500, 15,000, 30,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.9, p95 of at most 1 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 6% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 100 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=256 | yes | 0.916 | 0.643 | 8,883 | 163 | 25.8 | 0.07579 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.912 | 0.662 | 7,122 | 179 | 25.9 | 0.07718 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.919 | 0.651 | 8,984 | 217 | 42.1 | 0.07851 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.923 | 0.881 | 6,663 | 123 | 4.17 | 0.09021 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.456 | 0.0452 | 142,352 | 123 | 4.17 | 0.01925 | no: recall 0.456 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.661 | 0.0954 | 80,445 | 123 | 4.17 | 0.02295 | no: recall 0.661 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.727 | 0.136 | 42,072 | 163 | 25.8 | 0.0312 | no: recall 0.727 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.729 | 0.13 | 50,075 | 179 | 25.9 | 0.03241 | no: recall 0.729 is below 0.9 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.809 | 0.28 | 25,139 | 123 | 4.17 | 0.03839 | no: recall 0.809 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.813 | 0.213 | 33,877 | 163 | 25.8 | 0.03843 | no: recall 0.813 is below 0.9 |
| hnswlib HNSW M=16, ef=64 | yes | 0.803 | 0.22 | 27,353 | 179 | 25.9 | 0.03979 | no: recall 0.803 is below 0.9 |
| hnswlib HNSW M=32, ef=32 | yes | 0.796 | 0.224 | 29,696 | 217 | 42.1 | 0.04425 | no: recall 0.796 is below 0.9 |
| FAISS HNSW M=16, ef=128 | yes | 0.872 | 0.34 | 16,455 | 163 | 25.8 | 0.04974 | no: recall 0.872 is below 0.9 |
| hnswlib HNSW M=16, ef=128 | yes | 0.864 | 0.357 | 15,421 | 179 | 25.9 | 0.0519 | no: recall 0.864 is below 0.9 |
| hnswlib HNSW M=32, ef=64 | yes | 0.864 | 0.387 | 16,697 | 217 | 42.1 | 0.05682 | no: recall 0.864 is below 0.9 |
| binary scan + int8 rerank, oversample=4 | no | 0.318 | 1.04 | 2,511 | 36 | 0.273 | 0.1063 | no: recall 0.318 is below 0.9; p95 1.04 ms is over 1 ms |
| binary scan + int8 rerank, oversample=16 | no | 0.493 | 1.14 | 3,514 | 36 | 0.273 | 0.1164 | no: recall 0.493 is below 0.9; p95 1.14 ms is over 1 ms |
| binary scan + float32 rerank, oversample=4 | no | 0.318 | 1.04 | 3,369 | 125 | 0.146 | 0.1175 | no: recall 0.318 is below 0.9; p95 1.04 ms is over 1 ms |
| hnswlib HNSW M=32, ef=256 | yes | 0.961 | 1.17 | 4,409 | 217 | 42.1 | 0.1202 | no: p95 1.17 ms is over 1 ms |
| hnswlib HNSW M=16, ef=512 | yes | 0.953 | 1.26 | 4,210 | 179 | 25.9 | 0.1255 | no: p95 1.26 ms is over 1 ms |
| FAISS HNSW M=16, ef=512 | yes | 0.955 | 1.25 | 3,642 | 163 | 25.8 | 0.1274 | no: p95 1.25 ms is over 1 ms |
| binary scan + float32 rerank, oversample=16 | no | 0.494 | 1.14 | 3,370 | 125 | 0.146 | 0.1278 | no: recall 0.494 is below 0.9; p95 1.14 ms is over 1 ms |
| binary scan + int8 rerank, oversample=64 | no | 0.665 | 1.42 | 2,621 | 36 | 0.273 | 0.142 | no: recall 0.665 is below 0.9; p95 1.42 ms is over 1 ms |
| binary scan + float32 rerank, oversample=64 | no | 0.668 | 1.43 | 2,884 | 125 | 0.146 | 0.1541 | no: recall 0.668 is below 0.9; p95 1.43 ms is over 1 ms |
| int8 scan | no | 0.981 | 1.73 | 2,306 | 31.2 | 0.13 | 0.1727 | no: p95 1.73 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 1.73 | 2,222 | 151 | 0.128 | 0.1885 | no: p95 1.73 ms is over 1 ms |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 1.74 | 2,217 | 151 | 0.128 | 0.1894 | no: p95 1.74 ms is over 1 ms |
| hnswlib HNSW M=32, ef=512 | yes | 0.985 | 2.15 | 2,662 | 217 | 42.1 | 0.1948 | no: p95 2.15 ms is over 1 ms |
| exact float32 scan | no | 1.000 | 8.05 | 515 | 120 | 2.39e-05 | 0.7938 | no: p95 8.05 ms is over 1 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 8.11 | 8.05 |
| int8 scan | 0.986 | 0.981 | 1.75 | 1.73 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 1.78 | 1.73 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 1.78 | 1.74 |
| binary scan + int8 rerank, oversample=4 | 0.309 | 0.318 | 1.07 | 1.04 |
| binary scan + int8 rerank, oversample=16 | 0.416 | 0.493 | 1.29 | 1.14 |
| binary scan + int8 rerank, oversample=64 | 0.553 | 0.665 | 1.43 | 1.42 |
| binary scan + float32 rerank, oversample=4 | 0.309 | 0.318 | 1.07 | 1.04 |
| binary scan + float32 rerank, oversample=16 | 0.417 | 0.494 | 1.15 | 1.14 |
| binary scan + float32 rerank, oversample=64 | 0.553 | 0.668 | 1.43 | 1.43 |
| hnswlib HNSW M=16, ef=32 | 0.774 | 0.729 | 0.0888 | 0.13 |
| hnswlib HNSW M=16, ef=64 | 0.856 | 0.803 | 0.151 | 0.22 |
| hnswlib HNSW M=16, ef=128 | 0.875 | 0.864 | 0.306 | 0.357 |
| hnswlib HNSW M=16, ef=256 | 0.919 | 0.912 | 0.549 | 0.662 |
| hnswlib HNSW M=16, ef=512 | 0.983 | 0.953 | 1.06 | 1.26 |
| hnswlib HNSW M=32, ef=32 | 0.789 | 0.796 | 0.134 | 0.224 |
| hnswlib HNSW M=32, ef=64 | 0.853 | 0.864 | 0.271 | 0.387 |
| hnswlib HNSW M=32, ef=128 | 0.925 | 0.919 | 0.434 | 0.651 |
| hnswlib HNSW M=32, ef=256 | 0.982 | 0.961 | 0.866 | 1.17 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.985 | 1.68 | 2.15 |
| FAISS HNSW M=16, ef=32 | 0.740 | 0.727 | 0.0943 | 0.136 |
| FAISS HNSW M=16, ef=64 | 0.835 | 0.813 | 0.155 | 0.213 |
| FAISS HNSW M=16, ef=128 | 0.902 | 0.872 | 0.282 | 0.34 |
| FAISS HNSW M=16, ef=256 | 0.933 | 0.916 | 0.58 | 0.643 |
| FAISS HNSW M=16, ef=512 | 0.985 | 0.955 | 1.31 | 1.25 |
| FAISS IVF-Flat, nprobe=2 | 0.337 | 0.456 | 0.0527 | 0.0452 |
| FAISS IVF-Flat, nprobe=8 | 0.543 | 0.661 | 0.11 | 0.0954 |
| FAISS IVF-Flat, nprobe=32 | 0.743 | 0.809 | 0.315 | 0.28 |
| FAISS IVF-Flat, nprobe=128 | 0.892 | 0.923 | 1.02 | 0.881 |
