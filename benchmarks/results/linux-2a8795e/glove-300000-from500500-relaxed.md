# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.973, p95 2.62 ms, 1,908 queries/s, 31.2 MB, build 0.138 s
  - measured: recall 0.986, p95 3.81 ms, 2,226 queries/s, 31.2 MB, build 0.134 s
- True best: int8 scan
  - measured: recall 0.986, p95 3.81 ms, 2,226 queries/s, 31.2 MB, build 0.134 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 300,000 rows x 100 dimensions, cosine (predicted from samples of 7,500, 15,000, 30,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.95, p95 of at most 50 ms
- Machine: x86_64, Linux #1 SMP PREEMPT_DYNAMIC @0, avx512vnni kernels, Python 3.13.18, NumPy 2.6.0
- Timing noise on this machine: about 7% either way
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.986 | 3.81 | 2,226 | 31.2 | 0.134 | 0.00663 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 3.79 | 2,165 | 151 | 0.132 | 0.02125 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 3.95 | 2,222 | 151 | 0.132 | 0.02224 | yes |
| FAISS HNSW M=16, ef=512 | yes | 0.963 | 1.39 | 3,818 | 163 | 28.4 | 0.02285 | yes |
| exact float32 scan | no | 1.000 | 8.92 | 440 | 120 | 2.56e-05 | 0.02361 | yes |
| hnswlib HNSW M=16, ef=512 | yes | 0.963 | 1.16 | 4,586 | 179 | 23.1 | 0.02438 | yes |
| hnswlib HNSW M=32, ef=256 | yes | 0.964 | 1.18 | 4,492 | 217 | 43.8 | 0.03011 | yes |
| hnswlib HNSW M=32, ef=512 | yes | 0.990 | 2.22 | 2,425 | 217 | 43.8 | 0.0309 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.274 | 0.991 | 3,890 | 36 | 0.279 | 0.005482 | no: recall 0.274 is below 0.95 |
| binary scan + int8 rerank, oversample=16 | no | 0.460 | 1.07 | 3,613 | 36 | 0.279 | 0.005554 | no: recall 0.460 is below 0.95 |
| binary scan + int8 rerank, oversample=64 | no | 0.647 | 1.37 | 2,839 | 36 | 0.279 | 0.005842 | no: recall 0.647 is below 0.95 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.438 | 0.0638 | 126,303 | 123 | 4.28 | 0.01565 | no: recall 0.438 is below 0.95 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.667 | 0.118 | 61,226 | 123 | 4.28 | 0.01569 | no: recall 0.667 is below 0.95 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.842 | 0.316 | 19,034 | 123 | 4.28 | 0.01587 | no: recall 0.842 is below 0.95 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.937 | 0.998 | 6,188 | 123 | 4.28 | 0.01647 | no: recall 0.937 is below 0.95 |
| binary scan + float32 rerank, oversample=4 | no | 0.274 | 0.986 | 3,828 | 125 | 0.143 | 0.01658 | no: recall 0.274 is below 0.95 |
| binary scan + float32 rerank, oversample=16 | no | 0.460 | 1.06 | 3,540 | 125 | 0.143 | 0.01665 | no: recall 0.460 is below 0.95 |
| binary scan + float32 rerank, oversample=64 | no | 0.648 | 1.38 | 2,875 | 125 | 0.143 | 0.01694 | no: recall 0.648 is below 0.95 |
| FAISS HNSW M=16, ef=32 | yes | 0.721 | 0.148 | 49,318 | 163 | 28.4 | 0.02181 | no: recall 0.721 is below 0.95 |
| FAISS HNSW M=16, ef=64 | yes | 0.816 | 0.239 | 25,415 | 163 | 28.4 | 0.02189 | no: recall 0.816 is below 0.95 |
| FAISS HNSW M=16, ef=128 | yes | 0.883 | 0.421 | 12,798 | 163 | 28.4 | 0.02205 | no: recall 0.883 is below 0.95 |
| FAISS HNSW M=16, ef=256 | yes | 0.927 | 0.774 | 7,131 | 163 | 28.4 | 0.02235 | no: recall 0.927 is below 0.95 |
| hnswlib HNSW M=16, ef=32 | yes | 0.729 | 0.115 | 59,103 | 179 | 23.1 | 0.02352 | no: recall 0.729 is below 0.95 |
| hnswlib HNSW M=16, ef=64 | yes | 0.809 | 0.186 | 32,301 | 179 | 23.1 | 0.02358 | no: recall 0.809 is below 0.95 |
| hnswlib HNSW M=16, ef=128 | yes | 0.885 | 0.337 | 16,730 | 179 | 23.1 | 0.0237 | no: recall 0.885 is below 0.95 |
| hnswlib HNSW M=16, ef=256 | yes | 0.930 | 0.599 | 8,787 | 179 | 23.1 | 0.02393 | no: recall 0.930 is below 0.95 |
| hnswlib HNSW M=32, ef=32 | yes | 0.800 | 0.204 | 28,956 | 217 | 43.8 | 0.02933 | no: recall 0.800 is below 0.95 |
| hnswlib HNSW M=32, ef=64 | yes | 0.874 | 0.341 | 15,879 | 217 | 43.8 | 0.02944 | no: recall 0.874 is below 0.95 |
| hnswlib HNSW M=32, ef=128 | yes | 0.928 | 0.63 | 8,264 | 217 | 43.8 | 0.02968 | no: recall 0.928 is below 0.95 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 8.71 | 8.92 |
| int8 scan | 0.973 | 0.986 | 2.62 | 3.81 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 2.73 | 3.95 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 3.23 | 3.79 |
| binary scan + int8 rerank, oversample=4 | 0.233 | 0.274 | 1.03 | 0.991 |
| binary scan + int8 rerank, oversample=16 | 0.413 | 0.460 | 1.12 | 1.07 |
| binary scan + int8 rerank, oversample=64 | 0.552 | 0.647 | 1.42 | 1.37 |
| binary scan + float32 rerank, oversample=4 | 0.233 | 0.274 | 1.02 | 0.986 |
| binary scan + float32 rerank, oversample=16 | 0.417 | 0.460 | 1.11 | 1.06 |
| binary scan + float32 rerank, oversample=64 | 0.552 | 0.648 | 1.4 | 1.38 |
| hnswlib HNSW M=16, ef=32 | 0.714 | 0.729 | 0.0496 | 0.115 |
| hnswlib HNSW M=16, ef=64 | 0.810 | 0.809 | 0.129 | 0.186 |
| hnswlib HNSW M=16, ef=128 | 0.879 | 0.885 | 0.3 | 0.337 |
| hnswlib HNSW M=16, ef=256 | 0.935 | 0.930 | 0.556 | 0.599 |
| hnswlib HNSW M=16, ef=512 | 0.982 | 0.963 | 1.08 | 1.16 |
| hnswlib HNSW M=32, ef=32 | 0.758 | 0.800 | 0.0774 | 0.204 |
| hnswlib HNSW M=32, ef=64 | 0.842 | 0.874 | 0.138 | 0.341 |
| hnswlib HNSW M=32, ef=128 | 0.940 | 0.928 | 0.284 | 0.63 |
| hnswlib HNSW M=32, ef=256 | 0.988 | 0.964 | 0.566 | 1.18 |
| hnswlib HNSW M=32, ef=512 | 0.996 | 0.990 | 1.18 | 2.22 |
| FAISS HNSW M=16, ef=32 | 0.773 | 0.721 | 0.0885 | 0.148 |
| FAISS HNSW M=16, ef=64 | 0.810 | 0.816 | 0.203 | 0.239 |
| FAISS HNSW M=16, ef=128 | 0.909 | 0.883 | 0.299 | 0.421 |
| FAISS HNSW M=16, ef=256 | 0.955 | 0.927 | 0.634 | 0.774 |
| FAISS HNSW M=16, ef=512 | 0.985 | 0.963 | 1.25 | 1.39 |
| FAISS IVF-Flat, nprobe=2 | 0.342 | 0.438 | 0.0681 | 0.0638 |
| FAISS IVF-Flat, nprobe=8 | 0.557 | 0.667 | 0.125 | 0.118 |
| FAISS IVF-Flat, nprobe=32 | 0.743 | 0.842 | 0.349 | 0.316 |
| FAISS IVF-Flat, nprobe=128 | 0.887 | 0.937 | 0.981 | 0.998 |
