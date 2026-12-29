# The sample-based pick was the cheapest option at full size.

- Index needed? The sample's answer was right (not_needed / not_needed)
- Pick: int8 scan
  - predicted: recall 0.994, p95 0.064 ms, 62,541 queries/s, 31.2 MB, build 0.137 s
  - measured: recall 0.989, p95 0.0885 ms, 55,130 queries/s, 31.2 MB, build 0.152 s
- True best: int8 scan
  - measured: recall 0.989, p95 0.0885 ms, 55,130 queries/s, 31.2 MB, build 0.152 s
- Extra cost of the pick: 0.0%

## Conditions

- Data: 300,000 rows x 100 dimensions, cosine (predicted from samples of 7,500, 15,000, 30,000)
- Queries: 300, of which 300 filtered
- Targets: recall@10 of at least 0.9, at least 5000 queries/s
- Machine: Intel64 Family 6 Model 197 Stepping 2, GenuineIntel, Windows 10.0.26300, avxvnni kernels, Python 3.11.9, NumPy 2.4.6
- Latency: one query at a time on one thread, called from Python. Throughput: 4 threads
- Cost: CPU cores busy at 1000 queries/s with 1 rebuilds a day, plus memory at 8 GB per core. Relative, not money

## Every option at full size

| Option | Index? | Recall | p95 ms | Queries/s | MB | Build s | Cost | Meets targets |
|---|---|---:|---:|---:|---:|---:|---:|---|
| int8 scan | no | 0.989 | 0.0885 | 55,130 | 31.2 | 0.152 | 0.07167 | yes |
| int8 scan + float32 rerank, oversample=4 | no | 1.000 | 0.116 | 48,328 | 151 | 0.15 | 0.1084 | yes |
| int8 scan + float32 rerank, oversample=2 | no | 1.000 | 0.147 | 48,484 | 151 | 0.15 | 0.1175 | yes |
| exact float32 scan | no | 1.000 | 0.166 | 37,564 | 120 | 2.38e-05 | 0.1314 | yes |
| binary scan + int8 rerank, oversample=64 | no | 0.922 | 0.248 | 15,194 | 36 | 0.289 | 0.2073 | yes |
| binary scan + float32 rerank, oversample=64 | no | 0.927 | 0.293 | 17,801 | 125 | 0.176 | 0.2381 | yes |
| binary scan + int8 rerank, oversample=4 | no | 0.430 | 0.0558 | 77,949 | 36 | 0.289 | 0.04841 | no: recall 0.430 is below 0.9 |
| binary scan + float32 rerank, oversample=4 | no | 0.430 | 0.055 | 66,539 | 125 | 0.176 | 0.06477 | no: recall 0.430 is below 0.9 |
| FAISS IVF-Flat, nprobe=8 | yes | 0.264 | 0.0804 | 82,289 | 123 | 7.56 | 0.07938 | no: recall 0.264 is below 0.9 |
| FAISS IVF-Flat, nprobe=2 | yes | 0.106 | 0.122 | 97,013 | 123 | 7.56 | 0.09005 | no: recall 0.106 is below 0.9 |
| binary scan + int8 rerank, oversample=16 | no | 0.700 | 0.125 | 40,050 | 36 | 0.289 | 0.1013 | no: recall 0.700 is below 0.9 |
| FAISS IVF-Flat, nprobe=32 | yes | 0.496 | 0.152 | 55,695 | 123 | 7.56 | 0.1106 | no: recall 0.496 is below 0.9 |
| binary scan + float32 rerank, oversample=16 | no | 0.700 | 0.112 | 38,897 | 125 | 0.176 | 0.1111 | no: recall 0.700 is below 0.9 |
| FAISS IVF-Flat, nprobe=128 | yes | 0.739 | 0.28 | 20,688 | 123 | 7.56 | 0.1961 | no: recall 0.739 is below 0.9 |
| FAISS HNSW M=16, ef=32 | yes | 0.226 | 0.29 | 21,931 | 163 | 60.3 | 0.2154 | no: recall 0.226 is below 0.9 |
| FAISS HNSW M=16, ef=64 | yes | 0.325 | 0.42 | 13,360 | 163 | 60.3 | 0.3082 | no: recall 0.325 is below 0.9 |
| FAISS HNSW M=16, ef=128 | yes | 0.470 | 0.729 | 8,257 | 163 | 60.3 | 0.5169 | no: recall 0.470 is below 0.9 |
| FAISS HNSW M=16, ef=256 | yes | 0.602 | 1.32 | 3,693 | 163 | 60.3 | 0.9827 | no: recall 0.602 is below 0.9; 3.69e+03 queries/s is under 5000 |
| FAISS HNSW M=16, ef=512 | yes | 0.742 | 2.66 | 2,033 | 163 | 60.3 | 1.938 | no: recall 0.742 is below 0.9; 2.03e+03 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=32 | yes | 0.958 | 7.43 | 539 | 179 | 34 | 5.361 | no: 539 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=32 | yes | 0.992 | 8.04 | 486 | 217 | 54.2 | 6.086 | no: 486 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=64 | yes | 0.989 | 11.4 | 413 | 179 | 34 | 8.034 | no: 413 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=64 | yes | 0.999 | 14.1 | 237 | 217 | 54.2 | 11.38 | no: 237 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=128 | yes | 0.999 | 26 | 183 | 179 | 34 | 19.81 | no: 183 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=128 | yes | 1.000 | 24.5 | 149 | 217 | 54.2 | 20.25 | no: 149 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=256 | yes | 1.000 | 31.1 | 122 | 179 | 34 | 26.64 | no: 122 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=256 | yes | 1.000 | 37 | 91.4 | 217 | 54.2 | 32.66 | no: 91.4 queries/s is under 5000 |
| hnswlib HNSW M=16, ef=512 | yes | 1.000 | 44.2 | 77.3 | 179 | 34 | 40.28 | no: 77.3 queries/s is under 5000 |
| hnswlib HNSW M=32, ef=512 | yes | 1.000 | 61.3 | 37.2 | 217 | 54.2 | 50.84 | no: 37.2 queries/s is under 5000 |

## Prediction error

| Option | Recall predicted | Recall measured | p95 predicted | p95 measured |
|---|---:|---:|---:|---:|
| exact float32 scan | 1.000 | 1.000 | 0.169 | 0.166 |
| int8 scan | 0.994 | 0.989 | 0.064 | 0.0885 |
| int8 scan + float32 rerank, oversample=2 | 1.000 | 1.000 | 0.0701 | 0.147 |
| int8 scan + float32 rerank, oversample=4 | 1.000 | 1.000 | 0.0841 | 0.116 |
| binary scan + int8 rerank, oversample=4 | 0.150 | 0.430 | 0.07 | 0.0558 |
| binary scan + int8 rerank, oversample=16 | 0.620 | 0.700 | 0.0905 | 0.125 |
| binary scan + int8 rerank, oversample=64 | 0.880 | 0.922 | 0.239 | 0.248 |
| binary scan + float32 rerank, oversample=4 | 0.150 | 0.430 | 0.0492 | 0.055 |
| binary scan + float32 rerank, oversample=16 | 0.627 | 0.700 | 0.094 | 0.112 |
| binary scan + float32 rerank, oversample=64 | 0.900 | 0.927 | 0.245 | 0.293 |
| hnswlib HNSW M=16, ef=32 | 0.988 | 0.958 | 12 | 7.43 |
| hnswlib HNSW M=16, ef=64 | 1.000 | 0.989 | 16.6 | 11.4 |
| hnswlib HNSW M=16, ef=128 | 1.000 | 0.999 | 49.8 | 26 |
| hnswlib HNSW M=16, ef=256 | 1.000 | 1.000 | 76.7 | 31.1 |
| hnswlib HNSW M=16, ef=512 | 1.000 | 1.000 | 76.4 | 44.2 |
| hnswlib HNSW M=32, ef=32 | 1.000 | 0.992 | 20.3 | 8.04 |
| hnswlib HNSW M=32, ef=64 | 1.000 | 0.999 | 30.2 | 14.1 |
| hnswlib HNSW M=32, ef=128 | 1.000 | 1.000 | 66.9 | 24.5 |
| hnswlib HNSW M=32, ef=256 | 1.000 | 1.000 | 113 | 37 |
| hnswlib HNSW M=32, ef=512 | 1.000 | 1.000 | 129 | 61.3 |
| FAISS HNSW M=16, ef=32 | 0.169 | 0.226 | 0.105 | 0.29 |
| FAISS HNSW M=16, ef=64 | 0.225 | 0.325 | 0.469 | 0.42 |
| FAISS HNSW M=16, ef=128 | 0.317 | 0.470 | 1.24 | 0.729 |
| FAISS HNSW M=16, ef=256 | 0.407 | 0.602 | 1.66 | 1.32 |
| FAISS HNSW M=16, ef=512 | 0.420 | 0.742 | 2.05 | 2.66 |
| FAISS IVF-Flat, nprobe=2 | 0.052 | 0.106 | 0.0651 | 0.122 |
| FAISS IVF-Flat, nprobe=8 | 0.160 | 0.264 | 0.0627 | 0.0804 |
| FAISS IVF-Flat, nprobe=32 | 0.358 | 0.496 | 0.0929 | 0.152 |
| FAISS IVF-Flat, nprobe=128 | 0.622 | 0.739 | 0.192 | 0.28 |
