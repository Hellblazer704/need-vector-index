"""Check sample-based advice at full size on Fashion-MNIST or NYTimes vectors.

Five cases per run, chosen by the project's own review rather than during development. The reports
from that review are in results/review-fb6bd36.

Data: the train and test parquet files of
https://huggingface.co/datasets/open-vdb/fashion-mnist-784-euclidean (use --metric l2) or
https://huggingface.co/datasets/open-vdb/nytimes-256-angular (use --metric cosine), which
are copies of the ann-benchmarks files. Needs `pip install pyarrow`.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

from need_vector_index import CostModel, Problem, Targets, validate_many


def load(path: Path) -> np.ndarray:
    column = pq.read_table(path, columns=["emb"])["emb"]
    flat = np.concatenate([c.flatten().to_numpy(zero_copy_only=False) for c in column.chunks])
    vectors = flat.astype(np.float32).reshape(len(column), -1)
    return vectors[np.abs(vectors).sum(1) > 0]


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("train", type=Path)
    a.add_argument("test", type=Path)
    a.add_argument("--metric", choices=["l2", "cosine"], required=True)
    a.add_argument("--queries", type=int, default=300)
    a.add_argument("--filters", action="store_true", help="five filters matching 50%% to 0.2%%")
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()

    rng = np.random.default_rng(77)
    base, queries = load(a.train), load(a.test)
    base = base[rng.permutation(len(base))]
    queries = queries[rng.permutation(len(queries))[: a.queries]]
    masks = which = None
    if a.filters:  # two of the five depend on the vectors
        r = rng.random(len(base))
        rank = np.argsort(np.argsort(base[:, 0] + base[:, 5])) / len(base)
        masks = np.stack([r < 0.5, r < 0.02, rank < 0.1, rank > 0.7, r < 0.002])
        which = np.arange(len(queries)) % 5
    half = base.nbytes / 1e6 / 2
    cases = {
        "relaxed": (Targets(recall=0.95, p95_ms=50), CostModel(load_qps=1)),
        "tight": (Targets(recall=0.90, p95_ms=1), CostModel(load_qps=100)),
        "throughput": (Targets(recall=0.90, qps=5000), CostModel(load_qps=1000)),
        "recall98-3ms": (Targets(recall=0.98, p95_ms=3), CostModel(load_qps=100)),
        "half-memory": (Targets(recall=0.90, p95_ms=10, memory_mb=half), CostModel(load_qps=50)),
    }
    problem = Problem(base, queries, 10, a.metric, masks, which)
    results = validate_many(problem, list(cases.values()))
    for name, v in zip(cases, results, strict=True):
        said = v.recommendation
        print(f"{name}: said {said.verdict}, truth {v.true_verdict}, {v.outcome}")
    a.out.mkdir(parents=True, exist_ok=True)
    name = f"{len(base)}x{base.shape[1]}" + ("-filtered" if a.filters else "")
    report = json.dumps([v.as_dict() for v in results], default=str)
    (a.out / f"{name}.json").write_text(report, encoding="utf-8")
