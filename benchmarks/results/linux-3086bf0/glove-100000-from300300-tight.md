# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (not_needed_but_cheaper / not_needed_but_cheaper)
- Pick: hnswlib HNSW M=32, ef=128
  - predicted: recall 0.973, p95 0.412 ms, 10,225 queries/s, 72.4 MB, build 9.27 s
  - measured: recall 0.952, p95 0.367 ms, 19,646 queries/s, 72.4 MB, build 8.04 s
- True best: FAISS HNSW M=16, ef=128
  - measured: recall 0.907, p95 0.226 ms, 30,628 queries/s, 54.4 MB, build 5.8 s
- Extra cost of the pick: 51.5%

## Conditions

- Data: 100,000 rows x 100 dimensions, cosine (predicted from samples of 2,500, 5,000, 10,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.9, p95 of at most 1 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 7% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 100 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| FAISS HNSW M=16, ef=128 | yes | 0.907 | 0.226 | 30,628 | 54.4 | 5.8 | 0.02555 | yes |
| hnswlib HNSW M=16, ef=128 | yes | 0.900 | 0.248 | 30,140 | 59.7 | 5.62 | 0.02761 | yes |
| FAISS IVF-Flat, nprobe=128 | yes | 0.940 | 0.31 | 16,942 | 41.3 | 0.85 | 0.03173 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.952 | 0.367 | 19,646 | 72.4 | 8.04 | 0.0387 | yes |
| hnswlib HNSW M=16, ef=256 | yes | 0.950 | 0.412 | 15,904 | 59.7 | 5.62 | 0.04164 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.952 | 0.438 | 14,939 | 54.4 | 5.8 | 0.04392 | yes |
| int8 scan | no | 0.985 | 0.607 | 6,662 | 10.4 | 0.0426 | 0.05944 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.615 | 6,578 | 50.4 | 0.0432 | 0.06486 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.616 | 6,628 | 50.4 | 0.0432 | 0.06523 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.981 | 0.727 | 10,059 | 72.4 | 8.04 | 0.06848 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.981 | 0.812 | 8,310 | 59.7 | 5.62 | 0.07472 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.980 | 0.848 | 7,164 | 54.4 | 5.8 | 0.08034 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.418 | 0.0276 | 178,354 | 41.3 | 0.85 | 0.007559 | no: recall 0.418 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.658 | 0.0496 | 116,845 | 41.3 | 0.85 | 0.009204 | no: recall 0.658 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.757 | 0.0621 | 99,502 | 59.7 | 5.62 | 0.01231 | no: recall 0.757 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.761 | 0.0755 | 109,992 | 54.4 | 5.8 | 0.01256 | no: recall 0.761 is below 0.9 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.827 | 0.11 | 58,727 | 41.3 | 0.85 | 0.01406 | no: recall 0.827 is below 0.9 |
| hnswlib HNSW M=16, ef=64 | yes | 0.841 | 0.105 | 57,106 | 59.7 | 5.62 | 0.01576 | no: recall 0.841 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.844 | 0.131 | 59,565 | 54.4 | 5.8 | 0.0169 | no: recall 0.844 is below 0.9 |
| hnswlib HNSW M=32, ef=32 | yes | 0.816 | 0.109 | 66,916 | 72.4 | 8.04 | 0.01741 | no: recall 0.816 is below 0.9 |
| hnswlib HNSW M=32, ef=64 | yes | 0.897 | 0.229 | 35,919 | 72.4 | 8.04 | 0.02648 | no: recall 0.897 is below 0.9 |
| binary scan + int8 rerank, oversample=4 | no | 0.332 | 0.327 | 12,638 | 12 | 0.0921 | 0.03217 | no: recall 0.332 is below 0.9 |
| binary scan + float32 rerank, oversample=4 | no | 0.332 | 0.333 | 12,114 | 41.6 | 0.0489 | 0.03653 | no: recall 0.332 is below 0.9 |
| binary scan + int8 rerank, oversample=16 | no | 0.519 | 0.405 | 10,439 | 12 | 0.0921 | 0.03988 | no: recall 0.519 is below 0.9 |
| binary scan + float32 rerank, oversample=16 | no | 0.520 | 0.405 | 10,303 | 41.6 | 0.0489 | 0.04376 | no: recall 0.520 is below 0.9 |
| binary scan + int8 rerank, oversample=64 | no | 0.713 | 0.646 | 6,085 | 12 | 0.0921 | 0.06424 | no: recall 0.713 is below 0.9 |
| binary scan + float32 rerank, oversample=64 | no | 0.715 | 0.673 | 6,121 | 41.6 | 0.0489 | 0.07106 | no: recall 0.715 is below 0.9 |
| hnswlib HNSW M=32, ef=512 | yes | 0.996 | 1.3 | 5,586 | 72.4 | 8.04 | 0.1158 | no: p95 1.3 ms is over 1 ms |
| exact float32 scan | no | 1.000 | 1.33 | 2,845 | 40 | 2.71e-05 | 0.1339 | no: p95 1.33 ms is over 1 ms |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 1.49 | 1.33 |
| int8 scan | 0.989 | 0.985 | 0.59 | 0.607 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.604 | 0.615 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.61 | 0.616 |
| binary scan + int8 rerank, oversample=4 | 0.276 | 0.332 | 0.342 | 0.327 |
| binary scan + int8 rerank, oversample=16 | 0.410 | 0.519 | 0.415 | 0.405 |
| binary scan + int8 rerank, oversample=64 | 0.502 | 0.713 | 0.666 | 0.646 |
| binary scan + float32 rerank, oversample=4 | 0.276 | 0.332 | 0.348 | 0.333 |
| binary scan + float32 rerank, oversample=16 | 0.408 | 0.520 | 0.414 | 0.405 |
| binary scan + float32 rerank, oversample=64 | 0.469 | 0.715 | 0.677 | 0.673 |
| hnswlib HNSW M=16, ef=32 | 0.743 | 0.757 | 0.0648 | 0.0621 |
| hnswlib HNSW M=16, ef=64 | 0.809 | 0.841 | 0.117 | 0.105 |
| hnswlib HNSW M=16, ef=128 | 0.937 | 0.900 | 0.242 | 0.248 |
| hnswlib HNSW M=16, ef=256 | 0.983 | 0.950 | 0.558 | 0.412 |
| hnswlib HNSW M=16, ef=512 | 0.996 | 0.981 | 1.01 | 0.812 |
| hnswlib HNSW M=32, ef=32 | 0.848 | 0.816 | 0.119 | 0.109 |
| hnswlib HNSW M=32, ef=64 | 0.916 | 0.897 | 0.208 | 0.229 |
| hnswlib HNSW M=32, ef=128 | 0.973 | 0.952 | 0.412 | 0.367 |
| hnswlib HNSW M=32, ef=256 | 0.997 | 0.981 | 0.828 | 0.727 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.996 | 1.6 | 1.3 |
| FAISS HNSW M=16, ef=32 | 0.747 | 0.761 | 0.0689 | 0.0755 |
| FAISS HNSW M=16, ef=64 | 0.849 | 0.844 | 0.165 | 0.131 |
| FAISS HNSW M=16, ef=128 | 0.937 | 0.907 | 0.274 | 0.226 |
| FAISS HNSW M=16, ef=256 | 0.984 | 0.952 | 0.523 | 0.438 |
| FAISS HNSW M=16, ef=512 | 1.000 | 0.980 | 1.09 | 0.848 |
| FAISS IVF-Flat, nprobe=2 | 0.272 | 0.418 | 0.0323 | 0.0276 |
| FAISS IVF-Flat, nprobe=8 | 0.503 | 0.658 | 0.0582 | 0.0496 |
| FAISS IVF-Flat, nprobe=32 | 0.703 | 0.827 | 0.14 | 0.11 |
| FAISS IVF-Flat, nprobe=128 | 0.897 | 0.940 | 0.386 | 0.31 |
