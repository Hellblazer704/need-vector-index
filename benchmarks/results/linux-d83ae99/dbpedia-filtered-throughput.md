# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: binary scan + float32 rerank, oversample=4
  - predicted: recall 0.950, p95 0.403 ms, 15,137 queries/s, 241 MB, build 0.289 s
  - measured: recall 0.974, p95 0.45 ms, 13,855 queries/s, 241 MB, build 0.291 s
- True best: binary scan + int8 rerank, oversample=4
  - measured: recall 0.933, p95 0.435 ms, 14,583 queries/s, 65.8 MB, build 0.702 s
- Extra cost of the pick: 14.6%

## Conditions

- Data: 38,000 rows x 1536 dimensions, cosine (predicted from samples of 950, 1,900, 3,800)
- Queries: 462, of which 347 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 15% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=4 | no | 0.933 | 0.435 | 14,583 | 65.8 | 0.702 | 0.2837 | yes |
| binary scan + float32 rerank, oversample=4 | no | 0.974 | 0.45 | 13,855 | 241 | 0.291 | 0.3251 | yes |
| binary scan + int8 rerank, oversample=16 | no | 0.947 | 0.546 | 11,019 | 65.8 | 0.702 | 0.377 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.998 | 0.588 | 10,133 | 241 | 0.291 | 0.4435 | yes |
| FAISS HNSW M=16, ef=64 | yes | 0.935 | 0.714 | 7,008 | 239 | 11.4 | 0.6167 | yes |
| FAISS IVF-Flat, nprobe=32 | yes | 0.908 | 1.01 | 6,369 | 239 | 1.91 | 0.6506 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.948 | 0.915 | 6,232 | 65.8 | 0.702 | 0.6894 | yes |
| binary scan + float32 rerank, oversample=64 | no | 1.000 | 1.06 | 5,163 | 241 | 0.291 | 0.8456 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.557 | 0.259 | 17,659 | 239 | 1.91 | 0.2394 | no: recall 0.557 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.766 | 0.423 | 11,016 | 239 | 1.91 | 0.3286 | no: recall 0.766 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.884 | 0.442 | 11,516 | 239 | 11.4 | 0.3864 | no: recall 0.884 is below 0.9 |
| FAISS HNSW M=16, ef=128 | yes | 0.968 | 1.2 | 4,030 | 239 | 11.4 | 1.011 | no: 4.03e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=32 | yes | 0.976 | 4.85 | 2,299 | 241 | 9.65 | 1.402 | no: 2.3e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=256 | yes | 0.984 | 2.13 | 2,085 | 239 | 11.4 | 1.753 | no: 2.09e+03 queries/s is under 5000 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.976 | 3.31 | 1,889 | 239 | 1.91 | 1.871 | no: 1.89e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=32 | yes | 0.985 | 6.69 | 2,211 | 246 | 12.9 | 1.889 | no: 2.21e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=64 | yes | 0.992 | 9.72 | 1,177 | 241 | 9.65 | 2.646 | no: 1.18e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.992 | 3.68 | 1,373 | 239 | 11.4 | 3.051 | no: 1.37e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.996 | 11.9 | 953 | 246 | 12.9 | 3.155 | no: 953 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 5.83 | 2,428 | 292 | 0.42 | 3.284 | no: 2.43e+03 queries/s is under 5000 |
| int8 scan | no | 0.948 | 6.44 | 1,936 | 58.5 | 0.397 | 3.656 | no: 1.94e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 6.72 | 1,727 | 292 | 0.42 | 3.861 | no: 1.73e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.998 | 19 | 798 | 241 | 9.65 | 4.664 | no: 798 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 0.999 | 18.7 | 697 | 246 | 12.9 | 5.129 | no: 697 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 37.7 | 584 | 241 | 9.65 | 7.074 | no: 584 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 39.1 | 512 | 246 | 12.9 | 7.897 | no: 512 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 16.9 | 420 | 233 | 2.78e-05 | 9.066 | no: 420 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 40 | 348 | 246 | 12.9 | 11.25 | no: 348 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 44.3 | 340 | 241 | 9.65 | 11.47 | no: 340 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 21.4 | 16.9 |
| int8 scan | 0.957 | 0.948 | 5.49 | 6.44 |
| int8 scan + float32 rerank, oversample=2 | 0.989 | 1.000 | 5.15 | 6.72 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 5.1 | 5.83 |
| binary scan + int8 rerank, oversample=4 | 0.904 | 0.933 | 0.406 | 0.435 |
| binary scan + int8 rerank, oversample=16 | 0.940 | 0.947 | 0.679 | 0.546 |
| binary scan + int8 rerank, oversample=64 | 0.946 | 0.948 | 0.873 | 0.915 |
| binary scan + float32 rerank, oversample=4 | 0.950 | 0.974 | 0.403 | 0.45 |
| binary scan + float32 rerank, oversample=16 | 0.993 | 0.998 | 0.528 | 0.588 |
| binary scan + float32 rerank, oversample=64 | 1.000 | 1.000 | 1 | 1.06 |
| hnswlib HNSW M=16, ef=32 | 0.983 | 0.976 | 29 | 4.85 |
| hnswlib HNSW M=16, ef=64 | 0.994 | 0.992 | 29.1 | 9.72 |
| hnswlib HNSW M=16, ef=128 | 0.998 | 0.998 | 27.9 | 19 |
| hnswlib HNSW M=16, ef=256 | 0.999 | 0.999 | 28.1 | 37.7 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 28.9 | 44.3 |
| hnswlib HNSW M=32, ef=32 | 0.986 | 0.985 | 30.4 | 6.69 |
| hnswlib HNSW M=32, ef=64 | 0.997 | 0.996 | 29.9 | 11.9 |
| hnswlib HNSW M=32, ef=128 | 0.998 | 0.999 | 30.2 | 18.7 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 29.9 | 39.1 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 29 | 40 |
| FAISS HNSW M=16, ef=32 | 0.888 | 0.884 | 0.488 | 0.442 |
| FAISS HNSW M=16, ef=64 | 0.928 | 0.935 | 0.78 | 0.714 |
| FAISS HNSW M=16, ef=128 | 0.964 | 0.968 | 1.35 | 1.2 |
| FAISS HNSW M=16, ef=256 | 0.972 | 0.984 | 2.54 | 2.13 |
| FAISS HNSW M=16, ef=512 | 0.991 | 0.992 | 4.13 | 3.68 |
| FAISS IVF-Flat, nprobe=2 | 0.449 | 0.557 | 0.331 | 0.259 |
| FAISS IVF-Flat, nprobe=8 | 0.708 | 0.766 | 0.509 | 0.423 |
| FAISS IVF-Flat, nprobe=32 | 0.863 | 0.908 | 1.26 | 1.01 |
| FAISS IVF-Flat, nprobe=128 | 0.960 | 0.976 | 4.01 | 3.31 |
