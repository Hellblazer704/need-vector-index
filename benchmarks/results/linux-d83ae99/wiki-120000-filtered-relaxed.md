# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.970, p95 7.11 ms, 2,294 queries/s, 92.6 MB, build 0.504 s
  - measured: recall 0.972, p95 7.61 ms, 1,670 queries/s, 92.6 MB, build 0.501 s
- True best: binary scan + int8 rerank, oversample=16
  - measured: recall 0.962, p95 0.747 ms, 11,508 queries/s, 104 MB, build 0.962 s
- Extra cost of the pick: 4.2%

## Conditions

- Data: 120,000 rows x 768 dimensions, ip (predicted from samples of 3,000, 6,000, 12,000)
- Queries: 300, of which 225 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 5% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| binary scan + int8 rerank, oversample=16 | no | 0.962 | 0.747 | 11,508 | 104 | 0.962 | 0.01337 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.971 | 1.13 | 6,174 | 104 | 0.962 | 0.01357 | yes |
| int8 scan | no | 0.972 | 7.61 | 1,670 | 92.6 | 0.501 | 0.01394 | yes |
| binary scan + float32 rerank, oversample=16 | no | 0.985 | 0.755 | 11,370 | 380 | 0.452 | 0.04787 | yes |
| binary scan + float32 rerank, oversample=64 | no | 0.998 | 1.12 | 6,892 | 380 | 0.452 | 0.04808 | yes |
| exact float32 scan | no | 1.000 | 26.8 | 418 | 369 | 3.1e-05 | 0.05411 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 7.59 | 1,224 | 461 | 0.499 | 0.06003 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 7.74 | 1,874 | 461 | 0.499 | 0.06009 | yes |
| hnswlib HNSW M=16, ef=32 | yes | 0.986 | 42.7 | 334 | 392 | 22.5 | 0.06108 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.911 | 0.672 | 12,404 | 104 | 0.962 | 0.01332 | no: recall 0.911 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.431 | 0.229 | 12,003 | 374 | 5.32 | 0.04715 | no: recall 0.431 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.606 | 0.412 | 10,002 | 374 | 5.32 | 0.04721 | no: recall 0.606 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.768 | 1.09 | 6,270 | 374 | 5.32 | 0.04743 | no: recall 0.768 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.923 | 0.648 | 13,154 | 380 | 0.452 | 0.0478 | no: recall 0.923 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.900 | 3.63 | 2,811 | 374 | 5.32 | 0.04827 | no: recall 0.900 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.690 | 0.296 | 8,637 | 386 | 25.2 | 0.04963 | no: recall 0.690 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.763 | 0.495 | 5,058 | 386 | 25.2 | 0.04981 | no: recall 0.763 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.821 | 0.838 | 2,905 | 386 | 25.2 | 0.05009 | no: recall 0.821 is below 0.95 |
| FAISS HNSW M=16, ef=256 | yes | 0.870 | 1.51 | 1,479 | 386 | 25.2 | 0.05064 | no: recall 0.870 is below 0.95 |
| FAISS HNSW M=16, ef=512 | yes | 0.906 | 2.72 | 860 | 386 | 25.2 | 0.05166 | no: recall 0.906 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.993 | 71.5 | 220 | 392 | 22.5 | 0.06798 | no: p95 71.5 ms is over 50 ms |
| hnswlib HNSW M=32, ef=32 | yes | 0.993 | 57.4 | 245 | 408 | 41.8 | 0.06843 | no: p95 57.4 ms is over 50 ms |
| hnswlib HNSW M=16, ef=128 | yes | 0.997 | 84.9 | 131 | 392 | 22.5 | 0.07604 | no: p95 84.9 ms is over 50 ms |
| hnswlib HNSW M=32, ef=64 | yes | 0.995 | 90.3 | 130 | 408 | 41.8 | 0.07748 | no: p95 90.3 ms is over 50 ms |
| hnswlib HNSW M=32, ef=128 | yes | 0.998 | 103 | 129 | 408 | 41.8 | 0.08537 | no: p95 103 ms is over 50 ms |
| hnswlib HNSW M=16, ef=256 | yes | 0.999 | 92.1 | 101 | 392 | 22.5 | 0.08747 | no: p95 92.1 ms is over 50 ms |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 100 | 86.4 | 408 | 41.8 | 0.09328 | no: p95 100 ms is over 50 ms |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 97.9 | 76.3 | 392 | 22.5 | 0.09685 | no: p95 97.9 ms is over 50 ms |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 102 | 79.7 | 408 | 41.8 | 0.1024 | no: p95 102 ms is over 50 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 27.9 | 26.8 |
| int8 scan | 0.970 | 0.972 | 7.11 | 7.61 |
| int8 scan + float32 rerank, oversample=2 | 0.998 | 1.000 | 6.48 | 7.59 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 5.27 | 7.74 |
| binary scan + int8 rerank, oversample=4 | 0.871 | 0.911 | 0.618 | 0.672 |
| binary scan + int8 rerank, oversample=16 | 0.943 | 0.962 | 0.767 | 0.747 |
| binary scan + int8 rerank, oversample=64 | 0.966 | 0.971 | 1.07 | 1.13 |
| binary scan + float32 rerank, oversample=4 | 0.891 | 0.923 | 0.657 | 0.648 |
| binary scan + float32 rerank, oversample=16 | 0.966 | 0.985 | 0.773 | 0.755 |
| binary scan + float32 rerank, oversample=64 | 0.998 | 0.998 | 1.36 | 1.12 |
| hnswlib HNSW M=16, ef=32 | 0.988 | 0.986 | 57.5 | 42.7 |
| hnswlib HNSW M=16, ef=64 | 0.997 | 0.993 | 55.2 | 71.5 |
| hnswlib HNSW M=16, ef=128 | 0.997 | 0.997 | 57.6 | 84.9 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 0.999 | 59.3 | 92.1 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 58.3 | 97.9 |
| hnswlib HNSW M=32, ef=32 | 0.995 | 0.993 | 65.2 | 57.4 |
| hnswlib HNSW M=32, ef=64 | 0.999 | 0.995 | 62.5 | 90.3 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 0.998 | 62.3 | 103 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 62.5 | 100 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 61.4 | 102 |
| FAISS HNSW M=16, ef=32 | 0.596 | 0.690 | 0.312 | 0.296 |
| FAISS HNSW M=16, ef=64 | 0.680 | 0.763 | 0.482 | 0.495 |
| FAISS HNSW M=16, ef=128 | 0.734 | 0.821 | 0.809 | 0.838 |
| FAISS HNSW M=16, ef=256 | 0.812 | 0.870 | 1.45 | 1.51 |
| FAISS HNSW M=16, ef=512 | 0.862 | 0.906 | 2.63 | 2.72 |
| FAISS IVF-Flat, nprobe=2 | 0.288 | 0.431 | 0.338 | 0.229 |
| FAISS IVF-Flat, nprobe=8 | 0.503 | 0.606 | 0.64 | 0.412 |
| FAISS IVF-Flat, nprobe=32 | 0.697 | 0.768 | 1.76 | 1.09 |
| FAISS IVF-Flat, nprobe=128 | 0.880 | 0.900 | 5.82 | 3.63 |
