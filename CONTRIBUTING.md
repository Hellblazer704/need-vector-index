# Contributing

Bug reports, wrong recommendations and pull requests are welcome.

## Set up

You need Python 3.10+ and a C++17 compiler.

```
python -m venv .venv
.venv/bin/pip install ".[test,faiss]"      # Windows: .venv\Scripts\pip
.venv/bin/pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

Run the install line again after changing any source file. On Windows without Visual Studio, put
MinGW-w64 GCC on `PATH` and set `CMAKE_GENERATOR=Ninja` and `CXX=g++` first.

## Where things are

| Path | What it holds |
|---|---|
| `cpp/kernels_*.cpp` | distance kernels, one file per instruction set |
| `cpp/scan.cpp`, `cpp/hnsw.cpp` | index-free scans, hnswlib adapter |
| `src/need_vector_index/options.py` | the options compared, and the FAISS adapter |
| `src/need_vector_index/measure.py` | recall and timing |
| `src/need_vector_index/recommend.py` | full-size predictions and the choice |
| `src/need_vector_index/validate.py` | comparison with a full-size run |

## Rules for changes

- A new kernel must match the scalar one in `tests/test_native.py`. Keep standard library headers out
  of the per-instruction-set files.
- Tests must not depend on how fast or busy the machine is.
- Report every benchmark with its hardware, software versions and conditions, and include the runs
  that went badly.
- If you change a prediction after seeing a result, check it on data you did not use for the change.
