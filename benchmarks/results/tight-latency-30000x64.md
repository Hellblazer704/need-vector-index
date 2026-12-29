# MISS: the sample-based pick fails the targets at full size.

- Index needed? The sample's answer was right (not_needed_but_cheaper / not_needed_but_cheaper)
- Pick: FAISS IVF-Flat, nprobe=2
  - predicted: recall 0.988, p95 0.0114 ms, 478,085 queries/s, 8.1 MB, build 0.097 s
  - measured: recall 0.864, p95 0.0167 ms, 311,524 queries/s, 8.1 MB, build 0.2 s
  - fails: recall 0.864 is below 0.95
- True best: FAISS IVF-Flat, nprobe=8
  - measured: recall 1.000, p95 0.0301 ms, 255,162 queries/s, 8.1 MB, build 0.2 s

## Conditions

- Data: 30,000 rows x 64 dimensions, cosine (predicted from samples of 750, 1,500, 3,000)
- Queries: 200, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 0.15 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 50 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS IVF-Flat, nprobe=8 | yes | 1.000 | 0.0301 | 255,162 | 8.1 | 0.2 | 0.002251 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.996 | 0.0224 | 160,733 | 13.6 | 0.88 | 0.002697 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 1.000 | 0.0425 | 127,399 | 8.1 | 0.2 | 0.002711 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.998 | 0.0358 | 171,649 | 12 | 1.04 | 0.003057 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 1.000 | 0.051 | 101,118 | 13.6 | 0.88 | 0.003577 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.996 | 0.0343 | 123,160 | 17.4 | 1.13 | 0.003677 | yes |
| int8 scan | no | 0.978 | 0.0848 | 45,627 | 2.04 | 0.00929 | 0.003704 | yes |
| FAISS HNSW M=16, ef=64 | yes | 1.000 | 0.0639 | 90,805 | 12 | 1.04 | 0.004311 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 1.000 | 0.0604 | 73,320 | 17.4 | 1.13 | 0.004775 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 1.000 | 0.0754 | 64,531 | 13.6 | 0.88 | 0.004936 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.0971 | 42,396 | 9.72 | 0.00959 | 0.005139 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 1.000 | 0.119 | 38,763 | 8.1 | 0.2 | 0.005764 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 0.0979 | 45,994 | 17.4 | 1.13 | 0.005954 | yes |
| FAISS HNSW M=16, ef=128 | yes | 1.000 | 0.117 | 45,408 | 12 | 1.04 | 0.006036 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.121 | 40,853 | 9.72 | 0.00959 | 0.006469 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 0.126 | 31,075 | 13.6 | 0.88 | 0.006991 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.987 | 0.136 | 29,027 | 7.92 | 0.0108 | 0.007149 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.864 | 0.0167 | 311,524 | 8.1 | 0.2 | 0.001806 | no: recall 0.864 is below 0.95 |
| binary scan + int8 rerank, oversample=4 | no | 0.591 | 0.0792 | 48,136 | 2.28 | 0.0183 | 0.003621 | no: recall 0.591 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.591 | 0.0794 | 51,640 | 7.92 | 0.0108 | 0.00423 | no: recall 0.591 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.967 | 0.165 | 28,954 | 2.28 | 0.0183 | 0.006873 | no: p95 0.165 ms is over 0.15 ms |
| exact float32 scan | no | 1.000 | 0.194 | 20,563 | 7.68 | 2.17e-05 | 0.009619 | no: p95 0.194 ms is over 0.15 ms |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 0.205 | 23,239 | 17.4 | 1.13 | 0.009683 | no: p95 0.205 ms is over 0.15 ms |
| FAISS HNSW M=16, ef=256 | yes | 1.000 | 0.298 | 15,738 | 12 | 1.04 | 0.01318 | no: p95 0.298 ms is over 0.15 ms |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 0.312 | 14,174 | 13.6 | 0.88 | 0.01323 | no: p95 0.312 ms is over 0.15 ms |
| binary scan + int8 rerank, oversample=64 | no | 0.978 | 0.326 | 12,449 | 2.28 | 0.0183 | 0.01461 | no: p95 0.326 ms is over 0.15 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 0.38 | 11,928 | 17.4 | 1.13 | 0.01729 | no: p95 0.38 ms is over 0.15 ms |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.42 | 11,951 | 7.92 | 0.0108 | 0.01909 | no: p95 0.42 ms is over 0.15 ms |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 0.775 | 6,527 | 12 | 1.04 | 0.03218 | no: p95 0.775 ms is over 0.15 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.224 | 0.194 |
| int8 scan | 0.996 | 0.978 | 0.133 | 0.0848 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.116 | 0.0971 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.137 | 0.121 |
| binary scan + int8 rerank, oversample=4 | 0.570 | 0.591 | 0.0939 | 0.0792 |
| binary scan + int8 rerank, oversample=16 | 0.955 | 0.967 | 0.126 | 0.165 |
| binary scan + int8 rerank, oversample=64 | 0.970 | 0.978 | 0.415 | 0.326 |
| binary scan + float32 rerank, oversample=4 | 0.575 | 0.591 | 0.0793 | 0.0794 |
| binary scan + float32 rerank, oversample=16 | 0.985 | 0.987 | 0.129 | 0.136 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.329 | 0.42 |
| hnswlib HNSW M=16, ef=32 | 1.000 | 0.996 | 0.0186 | 0.0224 |
| hnswlib HNSW M=16, ef=64 | 1.000 | 1.000 | 0.068 | 0.051 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 1.000 | 0.0918 | 0.0754 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 0.31 | 0.126 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 0.431 | 0.312 |
| hnswlib HNSW M=32, ef=32 | 1.000 | 0.996 | 0.0492 | 0.0343 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 1.000 | 0.105 | 0.0604 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 0.14 | 0.0979 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 0.248 | 0.205 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 0.651 | 0.38 |
| FAISS HNSW M=16, ef=32 | 0.999 | 0.998 | 0.0332 | 0.0358 |
| FAISS HNSW M=16, ef=64 | 0.995 | 1.000 | 0.0885 | 0.0639 |
| FAISS HNSW M=16, ef=128 | 1.000 | 1.000 | 0.161 | 0.117 |
| FAISS HNSW M=16, ef=256 | 1.000 | 1.000 | 0.205 | 0.298 |
| FAISS HNSW M=16, ef=512 | 1.000 | 1.000 | 0.845 | 0.775 |
| FAISS IVF-Flat, nprobe=2 | 0.988 | 0.864 | 0.0114 | 0.0167 |
| FAISS IVF-Flat, nprobe=8 | 0.998 | 1.000 | 0.0233 | 0.0301 |
| FAISS IVF-Flat, nprobe=32 | 0.995 | 1.000 | 0.0422 | 0.0425 |
| FAISS IVF-Flat, nprobe=128 | 1.000 | 1.000 | 0.177 | 0.119 |
