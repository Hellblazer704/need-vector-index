"""Check sample-based advice at full size on SIFT image descriptors (128 dimensions, l2).

At 500,000 rows the "tight" and "throughput" targets should be out of reach of a plain scan, so this
is where always answering "no index needed" ought to fail. Same targets as glove_validation.py.

Data: train/train-00001-of-00001.parquet of
https://huggingface.co/datasets/open-vdb/sift-128-euclidean,
revision b60d3c1acf4b9012a0251b9152988a187caeb713, a copy of the ann-benchmarks file. Needs
`pip install pyarrow`.
"""

import argparse
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from glove_validation import run

from need_vector_index import Problem

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("data", type=Path)
    a.add_argument("--rows", type=int, default=500_000)
    a.add_argument("--queries", type=int, default=300)
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()
    column = pq.read_table(a.data, columns=["emb"])["emb"].slice(0, a.rows + a.queries)
    flat = np.concatenate([c.flatten().to_numpy(zero_copy_only=False) for c in column.chunks])
    vectors = flat.astype(np.float32).reshape(-1, 128)
    run(Problem(vectors[: a.rows], vectors[a.rows :], 10, "l2"), f"sift-{a.rows}", a.out)
