# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.981, p95 0.602 ms, 6,772 queries/s, 10.4 MB, build 0.0447 s
  - measured: recall 0.985, p95 0.617 ms, 6,821 queries/s, 10.4 MB, build 0.041 s
- True best: int8 scan
  - measured: recall 0.985, p95 0.617 ms, 6,821 queries/s, 10.4 MB, build 0.041 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 100,000 rows x 100 dimensions, cosine (predicted from samples of 2,500, 5,000, 10,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 6% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.985 | 0.617 | 6,821 | 10.4 | 0.041 | 0.001897 | yes |
| exact float32 scan | no | 1.000 | 1.38 | 3,054 | 40 | 2.2e-05 | 0.006338 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.614 | 6,570 | 50.4 | 0.0434 | 0.0069 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.629 | 6,312 | 50.4 | 0.0434 | 0.006911 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.976 | 0.809 | 7,580 | 54.4 | 5.83 | 0.007762 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.976 | 0.602 | 8,523 | 59.7 | 5.37 | 0.008202 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.978 | 0.49 | 11,143 | 72.4 | 7.47 | 0.009792 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.995 | 0.9 | 5,927 | 72.4 | 7.47 | 0.01014 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.286 | 0.339 | 12,411 | 12 | 0.0915 | 0.001819 | no: recall 0.286 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.478 | 0.412 | 10,274 | 12 | 0.0915 | 0.001888 | no: recall 0.478 is below 0.95 |
| binary scan + int8 rerank, oversample=64 | no | 0.673 | 0.654 | 6,312 | 12 | 0.0915 | 0.002136 | no: recall 0.673 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.426 | 0.0248 | 181,606 | 41.3 | 0.842 | 0.005223 | no: recall 0.426 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.647 | 0.0457 | 127,394 | 41.3 | 0.842 | 0.005239 | no: recall 0.647 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.827 | 0.111 | 48,019 | 41.3 | 0.842 | 0.005291 | no: recall 0.827 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.939 | 0.322 | 16,951 | 41.3 | 0.842 | 0.005481 | no: recall 0.939 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.286 | 0.344 | 12,446 | 41.6 | 0.0476 | 0.005521 | no: recall 0.286 is below 0.95 |
| binary scan + float32 rerank, oversample=16 | no | 0.478 | 0.42 | 10,162 | 41.6 | 0.0476 | 0.005597 | no: recall 0.478 is below 0.95 |
| binary scan + float32 rerank, oversample=64 | no | 0.675 | 0.671 | 6,133 | 41.6 | 0.0476 | 0.005853 | no: recall 0.675 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.729 | 0.065 | 109,866 | 54.4 | 5.83 | 0.007119 | no: recall 0.729 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.820 | 0.115 | 60,541 | 54.4 | 5.83 | 0.00716 | no: recall 0.820 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.892 | 0.225 | 30,347 | 54.4 | 5.83 | 0.007248 | no: recall 0.892 is below 0.95 |
| FAISS HNSW M=16, ef=256 | yes | 0.943 | 0.415 | 15,241 | 54.4 | 5.83 | 0.007416 | no: recall 0.943 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.723 | 0.0491 | 100,790 | 59.7 | 5.37 | 0.007742 | no: recall 0.723 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.830 | 0.101 | 58,768 | 59.7 | 5.37 | 0.007778 | no: recall 0.830 is below 0.95 |
| hnswlib HNSW M=16, ef=128 | yes | 0.895 | 0.159 | 32,093 | 59.7 | 5.37 | 0.007828 | no: recall 0.895 is below 0.95 |
| hnswlib HNSW M=16, ef=256 | yes | 0.944 | 0.318 | 16,742 | 59.7 | 5.37 | 0.007965 | no: recall 0.944 is below 0.95 |
| hnswlib HNSW M=32, ef=32 | yes | 0.813 | 0.0914 | 66,189 | 72.4 | 7.47 | 0.009464 | no: recall 0.813 is below 0.95 |
| hnswlib HNSW M=32, ef=64 | yes | 0.898 | 0.141 | 38,784 | 72.4 | 7.47 | 0.009508 | no: recall 0.898 is below 0.95 |
| hnswlib HNSW M=32, ef=128 | yes | 0.947 | 0.275 | 21,125 | 72.4 | 7.47 | 0.009609 | no: recall 0.947 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 1.49 | 1.38 |
| int8 scan | 0.981 | 0.985 | 0.602 | 0.617 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.619 | 0.614 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.619 | 0.629 |
| binary scan + int8 rerank, oversample=4 | 0.240 | 0.286 | 0.338 | 0.339 |
| binary scan + int8 rerank, oversample=16 | 0.379 | 0.478 | 0.41 | 0.412 |
| binary scan + int8 rerank, oversample=64 | 0.437 | 0.673 | 0.651 | 0.654 |
| binary scan + float32 rerank, oversample=4 | 0.240 | 0.286 | 0.337 | 0.344 |
| binary scan + float32 rerank, oversample=16 | 0.382 | 0.478 | 0.408 | 0.42 |
| binary scan + float32 rerank, oversample=64 | 0.413 | 0.675 | 0.658 | 0.671 |
| hnswlib HNSW M=16, ef=32 | 0.774 | 0.723 | 0.0576 | 0.0491 |
| hnswlib HNSW M=16, ef=64 | 0.828 | 0.830 | 0.0941 | 0.101 |
| hnswlib HNSW M=16, ef=128 | 0.907 | 0.895 | 0.202 | 0.159 |
| hnswlib HNSW M=16, ef=256 | 0.976 | 0.944 | 0.408 | 0.318 |
| hnswlib HNSW M=16, ef=512 | 0.997 | 0.976 | 0.827 | 0.602 |
| hnswlib HNSW M=32, ef=32 | 0.844 | 0.813 | 0.105 | 0.0914 |
| hnswlib HNSW M=32, ef=64 | 0.920 | 0.898 | 0.159 | 0.141 |
| hnswlib HNSW M=32, ef=128 | 0.983 | 0.947 | 0.322 | 0.275 |
| hnswlib HNSW M=32, ef=256 | 0.997 | 0.978 | 0.718 | 0.49 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.995 | 1.23 | 0.9 |
| FAISS HNSW M=16, ef=32 | 0.738 | 0.729 | 0.0528 | 0.065 |
| FAISS HNSW M=16, ef=64 | 0.840 | 0.820 | 0.0934 | 0.115 |
| FAISS HNSW M=16, ef=128 | 0.936 | 0.892 | 0.185 | 0.225 |
| FAISS HNSW M=16, ef=256 | 0.985 | 0.943 | 0.481 | 0.415 |
| FAISS HNSW M=16, ef=512 | 0.998 | 0.976 | 1.14 | 0.809 |
| FAISS IVF-Flat, nprobe=2 | 0.277 | 0.426 | 0.0295 | 0.0248 |
| FAISS IVF-Flat, nprobe=8 | 0.473 | 0.647 | 0.0516 | 0.0457 |
| FAISS IVF-Flat, nprobe=32 | 0.697 | 0.827 | 0.152 | 0.111 |
| FAISS IVF-Flat, nprobe=128 | 0.895 | 0.939 | 0.424 | 0.322 |
