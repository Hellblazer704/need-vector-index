# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.979, p95 0.0789 ms, 70,045 queries/s, 31.2 MB, build 0.138 s
  - measured: recall 0.988, p95 0.0855 ms, 67,566 queries/s, 31.2 MB, build 0.131 s
- True best: int8 scan
  - measured: recall 0.988, p95 0.0855 ms, 67,566 queries/s, 31.2 MB, build 0.131 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 300,000 rows x 100 dimensions, cosine (predicted from samples of 7,500, 15,000, 30,000)
- Queries: 300, of which 300 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 6% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.988 | 0.0855 | 67,566 | 31.2 | 0.131 | 0.08202 | yes |
| exact float32 scan | no | 1.000 | 0.0897 | 42,552 | 120 | 2.22e-05 | 0.09479 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.0889 | 52,013 | 151 | 0.132 | 0.1013 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.1 | 53,864 | 151 | 0.132 | 0.1083 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.926 | 0.228 | 21,307 | 36 | 0.28 | 0.2074 | yes |
| binary scan + float32 rerank, oversample=64 | no | 0.932 | 0.244 | 21,162 | 125 | 0.146 | 0.2334 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.447 | 0.0505 | 90,121 | 36 | 0.28 | 0.0498 | no: recall 0.447 is below 0.9 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.126 | 0.0395 | 116,888 | 123 | 6.39 | 0.04988 | no: recall 0.126 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.282 | 0.0501 | 96,231 | 123 | 6.39 | 0.05844 | no: recall 0.282 is below 0.9 |
| binary scan + float32 rerank, oversample=4 | no | 0.447 | 0.0587 | 85,552 | 125 | 0.146 | 0.06459 | no: recall 0.447 is below 0.9 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.494 | 0.0876 | 83,635 | 123 | 6.39 | 0.08405 | no: recall 0.494 is below 0.9 |
| binary scan + int8 rerank, oversample=16 | no | 0.720 | 0.0998 | 48,988 | 36 | 0.28 | 0.0931 | no: recall 0.720 is below 0.9 |
| binary scan + float32 rerank, oversample=16 | no | 0.720 | 0.111 | 47,806 | 125 | 0.146 | 0.107 | no: recall 0.720 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.228 | 0.162 | 32,907 | 163 | 33.5 | 0.1415 | no: recall 0.228 is below 0.9 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.729 | 0.182 | 26,690 | 123 | 6.39 | 0.1644 | no: recall 0.729 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.342 | 0.262 | 17,145 | 163 | 33.5 | 0.2232 | no: recall 0.342 is below 0.9 |
| FAISS HNSW M=16, ef=128 | yes | 0.459 | 0.448 | 8,633 | 163 | 33.5 | 0.3949 | no: recall 0.459 is below 0.9 |
| FAISS HNSW M=16, ef=256 | yes | 0.603 | 0.795 | 5,597 | 163 | 33.5 | 0.7017 | no: recall 0.603 is below 0.9 |
| FAISS HNSW M=16, ef=512 | yes | 0.736 | 1.45 | 2,966 | 163 | 33.5 | 1.256 | no: recall 0.736 is below 0.9; 2.97e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=32 | yes | 0.957 | 7.29 | 859 | 179 | 27 | 5.299 | no: 859 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=32 | yes | 0.989 | 11.9 | 387 | 217 | 42.1 | 8.813 | no: 387 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=64 | yes | 0.989 | 11.9 | 455 | 179 | 27 | 9.636 | no: 455 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.998 | 18.2 | 191 | 217 | 42.1 | 14.85 | no: 191 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.999 | 19.9 | 255 | 179 | 27 | 17.22 | no: 255 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 28.9 | 150 | 217 | 42.1 | 25.34 | no: 150 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 33.3 | 140 | 179 | 27 | 29.96 | no: 140 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 44.1 | 99.1 | 217 | 42.1 | 40.34 | no: 99.1 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 53.5 | 82.3 | 179 | 27 | 50.16 | no: 82.3 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 70 | 62.7 | 217 | 42.1 | 64.19 | no: 62.7 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.0847 | 0.0897 |
| int8 scan | 0.979 | 0.988 | 0.0789 | 0.0855 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.0825 | 0.0889 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.0896 | 0.1 |
| binary scan + int8 rerank, oversample=4 | 0.164 | 0.447 | 0.0466 | 0.0505 |
| binary scan + int8 rerank, oversample=16 | 0.678 | 0.720 | 0.0962 | 0.0998 |
| binary scan + int8 rerank, oversample=64 | 0.940 | 0.926 | 0.231 | 0.228 |
| binary scan + float32 rerank, oversample=4 | 0.164 | 0.447 | 0.0625 | 0.0587 |
| binary scan + float32 rerank, oversample=16 | 0.694 | 0.720 | 0.111 | 0.111 |
| binary scan + float32 rerank, oversample=64 | 0.947 | 0.932 | 0.254 | 0.244 |
| hnswlib HNSW M=16, ef=32 | 0.996 | 0.957 | 31.7 | 7.29 |
| hnswlib HNSW M=16, ef=64 | 1.000 | 0.989 | 43.7 | 11.9 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 0.999 | 60.2 | 19.9 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 91.2 | 33.3 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 98.9 | 53.5 |
| hnswlib HNSW M=32, ef=32 | 1.000 | 0.989 | 36.4 | 11.9 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 0.998 | 55.6 | 18.2 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 76.9 | 28.9 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 132 | 44.1 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 136 | 70 |
| FAISS HNSW M=16, ef=32 | 0.190 | 0.228 | 0.113 | 0.162 |
| FAISS HNSW M=16, ef=64 | 0.309 | 0.342 | 0.192 | 0.262 |
| FAISS HNSW M=16, ef=128 | 0.434 | 0.459 | 0.352 | 0.448 |
| FAISS HNSW M=16, ef=256 | 0.556 | 0.603 | 0.69 | 0.795 |
| FAISS HNSW M=16, ef=512 | 0.688 | 0.736 | 1.36 | 1.45 |
| FAISS IVF-Flat, nprobe=2 | 0.082 | 0.126 | 0.0394 | 0.0395 |
| FAISS IVF-Flat, nprobe=8 | 0.213 | 0.282 | 0.0572 | 0.0501 |
| FAISS IVF-Flat, nprobe=32 | 0.427 | 0.494 | 0.0887 | 0.0876 |
| FAISS IVF-Flat, nprobe=128 | 0.670 | 0.729 | 0.196 | 0.182 |
