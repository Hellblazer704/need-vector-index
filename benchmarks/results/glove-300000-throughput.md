# The sample-based pick met the targets, but was not the cheapest option.

- Index needed? The sample's answer was right (needed / needed)
- Pick: hnswlib HNSW M=32, ef=128
  - predicted: recall 0.910, p95 0.776 ms, 6,875 queries/s, 217 MB, build 38.3 s
  - measured: recall 0.923, p95 0.593 ms, 7,903 queries/s, 217 MB, build 50.5 s
- True best: hnswlib HNSW M=16, ef=256
  - measured: recall 0.927, p95 0.49 ms, 7,778 queries/s, 179 MB, build 32 s
- Extra cost of the pick: 3.3%

## Conditions

- Data: 300,000 rows x 100 dimensions, cosine (predicted from samples of 7,500, 15,000, 30,000)
- Queries: 300, of which 0 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| hnswlib HNSW M=16, ef=256 | yes | 0.927 | 0.49 | 7,778 | 179 | 32 | 0.3955 | yes |
| hnswlib HNSW M=32, ef=128 | yes | 0.923 | 0.593 | 7,903 | 217 | 50.5 | 0.4083 | yes |
| FAISS HNSW M=16, ef=256 | yes | 0.924 | 0.761 | 5,374 | 163 | 38.8 | 0.659 | yes |
| FAISS IVF-Flat, nprobe=2 | yes | 0.454 | 0.0621 | 70,082 | 123 | 7.28 | 0.07076 | no: recall 0.454 is below 0.9 |
| hnswlib HNSW M=16, ef=32 | yes | 0.718 | 0.117 | 40,796 | 179 | 32 | 0.1049 | no: recall 0.718 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.667 | 0.11 | 40,485 | 123 | 7.28 | 0.1085 | no: recall 0.667 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.717 | 0.143 | 34,157 | 163 | 38.8 | 0.1312 | no: recall 0.717 is below 0.9 |
| hnswlib HNSW M=32, ef=32 | yes | 0.788 | 0.153 | 26,202 | 217 | 50.5 | 0.1401 | no: recall 0.788 is below 0.9 |
| hnswlib HNSW M=16, ef=64 | yes | 0.812 | 0.17 | 23,863 | 179 | 32 | 0.1417 | no: recall 0.812 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.798 | 0.229 | 19,797 | 163 | 38.8 | 0.1965 | no: recall 0.798 is below 0.9 |
| hnswlib HNSW M=16, ef=128 | yes | 0.876 | 0.245 | 13,808 | 179 | 32 | 0.2199 | no: recall 0.876 is below 0.9 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.831 | 0.267 | 15,527 | 123 | 7.28 | 0.232 | no: recall 0.831 is below 0.9 |
| hnswlib HNSW M=32, ef=64 | yes | 0.858 | 0.325 | 14,808 | 217 | 50.5 | 0.2429 | no: recall 0.858 is below 0.9 |
| FAISS HNSW M=16, ef=128 | yes | 0.875 | 0.4 | 10,609 | 163 | 38.8 | 0.3446 | no: recall 0.875 is below 0.9 |
| binary scan + int8 rerank, oversample=4 | no | 0.306 | 0.539 | 5,994 | 36 | 0.298 | 0.511 | no: recall 0.306 is below 0.9 |
| binary scan + float32 rerank, oversample=4 | no | 0.306 | 0.565 | 5,938 | 125 | 0.146 | 0.5246 | no: recall 0.306 is below 0.9 |
| binary scan + float32 rerank, oversample=16 | no | 0.472 | 0.645 | 5,526 | 125 | 0.146 | 0.5985 | no: recall 0.472 is below 0.9 |
| binary scan + int8 rerank, oversample=16 | no | 0.472 | 0.815 | 5,723 | 36 | 0.298 | 0.6364 | no: recall 0.472 is below 0.9 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.939 | 0.752 | 4,522 | 123 | 7.28 | 0.666 | no: 4.52e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 0.967 | 0.97 | 4,593 | 217 | 50.5 | 0.705 | no: 4.59e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 0.960 | 0.902 | 4,087 | 179 | 32 | 0.7153 | no: 4.09e+03 queries/s is under 5000 |
| binary scan + int8 rerank, oversample=64 | no | 0.642 | 1.23 | 4,114 | 36 | 0.298 | 0.9139 | no: recall 0.642 is below 0.9; 4.11e+03 queries/s is under 5000 |
| binary scan + float32 rerank, oversample=64 | no | 0.643 | 1.03 | 4,016 | 125 | 0.146 | 0.9174 | no: recall 0.643 is below 0.9; 4.02e+03 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 0.990 | 1.63 | 2,597 | 217 | 50.5 | 1.224 | no: 2.6e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.955 | 1.77 | 2,638 | 163 | 38.8 | 1.46 | no: 2.64e+03 queries/s is under 5000 |
| int8 scan | no | 0.983 | 2.2 | 1,584 | 31.2 | 0.136 | 1.89 | no: 1.58e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 2.14 | 1,610 | 151 | 0.132 | 1.9 | no: 1.61e+03 queries/s is under 5000 |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 2.21 | 1,637 | 151 | 0.132 | 1.96 | no: 1.64e+03 queries/s is under 5000 |
| exact float32 scan | no | 1.000 | 6.82 | 506 | 120 | 3.73e-05 | 5.98 | no: 506 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 6.32 | 6.82 |
| int8 scan | 0.979 | 0.983 | 2.11 | 2.2 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 2.06 | 2.21 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 2.26 | 2.14 |
| binary scan + int8 rerank, oversample=4 | 0.267 | 0.306 | 0.625 | 0.539 |
| binary scan + int8 rerank, oversample=16 | 0.435 | 0.472 | 0.729 | 0.815 |
| binary scan + int8 rerank, oversample=64 | 0.538 | 0.642 | 0.909 | 1.23 |
| binary scan + float32 rerank, oversample=4 | 0.267 | 0.306 | 0.658 | 0.565 |
| binary scan + float32 rerank, oversample=16 | 0.435 | 0.472 | 0.693 | 0.645 |
| binary scan + float32 rerank, oversample=64 | 0.539 | 0.643 | 0.999 | 1.03 |
| hnswlib HNSW M=16, ef=32 | 0.679 | 0.718 | 0.107 | 0.117 |
| hnswlib HNSW M=16, ef=64 | 0.735 | 0.812 | 0.278 | 0.17 |
| hnswlib HNSW M=16, ef=128 | 0.750 | 0.876 | 0.266 | 0.245 |
| hnswlib HNSW M=16, ef=256 | 0.837 | 0.927 | 0.519 | 0.49 |
| hnswlib HNSW M=16, ef=512 | 0.960 | 0.960 | 1.48 | 0.902 |
| hnswlib HNSW M=32, ef=32 | 0.720 | 0.788 | 0.216 | 0.153 |
| hnswlib HNSW M=32, ef=64 | 0.744 | 0.858 | 0.304 | 0.325 |
| hnswlib HNSW M=32, ef=128 | 0.910 | 0.923 | 0.776 | 0.593 |
| hnswlib HNSW M=32, ef=256 | 0.966 | 0.967 | 2.79 | 0.97 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 0.990 | 3.76 | 1.63 |
| FAISS HNSW M=16, ef=32 | 0.690 | 0.717 | 0.291 | 0.143 |
| FAISS HNSW M=16, ef=64 | 0.695 | 0.798 | 0.461 | 0.229 |
| FAISS HNSW M=16, ef=128 | 0.713 | 0.875 | 1.48 | 0.4 |
| FAISS HNSW M=16, ef=256 | 0.867 | 0.924 | 1.24 | 0.761 |
| FAISS HNSW M=16, ef=512 | 0.988 | 0.955 | 3.2 | 1.77 |
| FAISS IVF-Flat, nprobe=2 | 0.328 | 0.454 | 0.0888 | 0.0621 |
| FAISS IVF-Flat, nprobe=8 | 0.582 | 0.667 | 0.128 | 0.11 |
| FAISS IVF-Flat, nprobe=32 | 0.778 | 0.831 | 0.331 | 0.267 |
| FAISS IVF-Flat, nprobe=128 | 0.920 | 0.939 | 1.16 | 0.752 |
