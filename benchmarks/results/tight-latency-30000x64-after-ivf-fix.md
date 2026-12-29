# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed_but_cheaper / not_needed_but_cheaper)
- Pick: FAISS IVF-Flat, nprobe=8
  - predicted: recall 1.000, p95 0.0231 ms, 269,139 queries/s, 8.1 MB, build 0.0621 s
  - measured: recall 1.000, p95 0.0161 ms, 273,962 queries/s, 8.1 MB, build 0.184 s
- True best: FAISS IVF-Flat, nprobe=8
  - measured: recall 1.000, p95 0.0161 ms, 273,962 queries/s, 8.1 MB, build 0.184 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 30,000 rows x 64 dimensions, cosine (predicted from samples of 750, 1,500, 3,000)
- Queries: 200, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 0.15 ms
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 50 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS IVF-Flat, nprobe=8 | yes | 1.000 | 0.0161 | 273,962 | 8.1 | 0.184 | 0.001761 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 1.000 | 0.0358 | 135,238 | 8.1 | 0.184 | 0.002623 | yes |
| hnswlib HNSW M=16, ef=64 | yes | 1.000 | 0.034 | 101,019 | 13.6 | 1.03 | 0.003192 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.996 | 0.0546 | 147,771 | 13.6 | 1.03 | 0.003522 | yes |
| FAISS HNSW M=16, ef=32 | yes | 0.998 | 0.0682 | 141,340 | 12 | 1.07 | 0.003666 | yes |
| int8 scan | no | 0.978 | 0.0907 | 44,156 | 2.04 | 0.00724 | 0.004135 | yes |
| hnswlib HNSW M=32, ef=32 | yes | 0.997 | 0.057 | 111,902 | 17.4 | 1.28 | 0.004182 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 1.000 | 0.0662 | 63,896 | 13.6 | 1.03 | 0.004496 | yes |
| hnswlib HNSW M=32, ef=64 | yes | 1.000 | 0.0553 | 72,805 | 17.4 | 1.28 | 0.004554 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 1.000 | 0.104 | 47,132 | 8.1 | 0.184 | 0.005201 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.102 | 39,542 | 9.72 | 0.00962 | 0.005447 | yes |
| FAISS HNSW M=16, ef=64 | yes | 1.000 | 0.119 | 74,885 | 12 | 1.07 | 0.005671 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.11 | 40,890 | 9.72 | 0.00962 | 0.006094 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.967 | 0.126 | 29,370 | 2.28 | 0.0189 | 0.006427 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.987 | 0.137 | 31,722 | 7.92 | 0.0101 | 0.006615 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.864 | 0.0165 | 332,448 | 8.1 | 0.184 | 0.001768 | no: recall 0.864 is below 0.95 |
| binary scan + int8 rerank, oversample=4 | no | 0.591 | 0.107 | 49,725 | 2.28 | 0.0189 | 0.004356 | no: recall 0.591 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.591 | 0.117 | 52,165 | 7.92 | 0.0101 | 0.005221 | no: recall 0.591 is below 0.95 |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 0.161 | 41,406 | 17.4 | 1.28 | 0.006678 | no: p95 0.161 ms is over 0.15 ms |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 0.18 | 31,988 | 13.6 | 1.03 | 0.00776 | no: p95 0.18 ms is over 0.15 ms |
| FAISS HNSW M=16, ef=128 | yes | 1.000 | 0.266 | 35,926 | 12 | 1.07 | 0.01004 | no: p95 0.266 ms is over 0.15 ms |
| exact float32 scan | no | 1.000 | 0.213 | 20,664 | 7.68 | 3.39e-05 | 0.01007 | no: p95 0.213 ms is over 0.15 ms |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 0.257 | 22,237 | 17.4 | 1.28 | 0.01118 | no: p95 0.257 ms is over 0.15 ms |
| binary scan + int8 rerank, oversample=64 | no | 0.978 | 0.328 | 12,658 | 2.28 | 0.0189 | 0.01538 | no: p95 0.328 ms is over 0.15 ms |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 0.42 | 12,226 | 7.92 | 0.0101 | 0.01651 | no: p95 0.42 ms is over 0.15 ms |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 0.567 | 16,108 | 13.6 | 1.03 | 0.01777 | no: p95 0.567 ms is over 0.15 ms |
| FAISS HNSW M=16, ef=256 | yes | 1.000 | 0.557 | 13,955 | 12 | 1.07 | 0.02007 | no: p95 0.557 ms is over 0.15 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 0.689 | 11,258 | 17.4 | 1.28 | 0.02442 | no: p95 0.689 ms is over 0.15 ms |
| FAISS HNSW M=16, ef=512 | yes | 1.000 | 0.951 | 6,447 | 12 | 1.07 | 0.03572 | no: p95 0.951 ms is over 0.15 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.246 | 0.213 |
| int8 scan | 0.996 | 0.978 | 0.085 | 0.0907 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.0976 | 0.11 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.108 | 0.102 |
| binary scan + int8 rerank, oversample=4 | 0.570 | 0.591 | 0.0747 | 0.107 |
| binary scan + int8 rerank, oversample=16 | 0.955 | 0.967 | 0.136 | 0.126 |
| binary scan + int8 rerank, oversample=64 | 0.970 | 0.978 | 0.301 | 0.328 |
| binary scan + float32 rerank, oversample=4 | 0.575 | 0.591 | 0.0664 | 0.117 |
| binary scan + float32 rerank, oversample=16 | 0.985 | 0.987 | 0.171 | 0.137 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 0.326 | 0.42 |
| hnswlib HNSW M=16, ef=32 | 1.000 | 0.996 | 0.0182 | 0.0546 |
| hnswlib HNSW M=16, ef=64 | 1.000 | 1.000 | 0.0418 | 0.034 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 1.000 | 0.0898 | 0.0662 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 0.194 | 0.18 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 0.409 | 0.567 |
| hnswlib HNSW M=32, ef=32 | 1.000 | 0.997 | 0.0318 | 0.057 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 1.000 | 0.11 | 0.0553 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 0.117 | 0.161 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 0.399 | 0.257 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 0.547 | 0.689 |
| FAISS HNSW M=16, ef=32 | 0.999 | 0.998 | 0.338 | 0.0682 |
| FAISS HNSW M=16, ef=64 | 0.995 | 1.000 | 0.816 | 0.119 |
| FAISS HNSW M=16, ef=128 | 1.000 | 1.000 | 0.403 | 0.266 |
| FAISS HNSW M=16, ef=256 | 1.000 | 1.000 | 1.56 | 0.557 |
| FAISS HNSW M=16, ef=512 | 1.000 | 1.000 | 0.494 | 0.951 |
| FAISS IVF-Flat, nprobe=2 | 0.897 | 0.864 | 0.0167 | 0.0165 |
| FAISS IVF-Flat, nprobe=8 | 1.000 | 1.000 | 0.0231 | 0.0161 |
| FAISS IVF-Flat, nprobe=32 | 1.000 | 1.000 | 0.0399 | 0.0358 |
| FAISS IVF-Flat, nprobe=128 | 1.000 | 1.000 | 0.118 | 0.104 |
