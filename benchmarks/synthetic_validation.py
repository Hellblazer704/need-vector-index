"""Small validation runs on synthetic clustered vectors.

Synthetic data exercises the method; it says little about any real embedding model. Run it on a
quiet machine, because every number here is a timing.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from need_vector_index import CostModel, Problem, Targets, validate, validation_text


def clustered(n, d, seed, clusters=200, noise=0.6):
    rng = np.random.default_rng(seed)
    centers = np.random.default_rng(99).normal(size=(clusters, d))
    return (centers[rng.integers(clusters, size=n)] + noise * rng.normal(size=(n, d))).astype("f4")


def scenarios(p95_ms):
    yield "relaxed", Targets(recall=0.95, p95_ms=20), CostModel(), None
    yield "tight-latency", Targets(recall=0.95, p95_ms=p95_ms), CostModel(load_qps=50), None
    yield "busy", Targets(recall=0.95, p95_ms=20), CostModel(load_qps=2000), None
    yield "filtered-1pct", Targets(recall=0.95, p95_ms=p95_ms), CostModel(load_qps=50), 0.01


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--rows", type=int, default=20_000)
    a.add_argument("--dim", type=int, default=128)
    a.add_argument("--p95-ms", type=float, default=0.25)
    a.add_argument("--only")
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()
    base, queries = clustered(a.rows, a.dim, 1), clustered(200, a.dim, 2)
    for name, targets, cost, share in scenarios(a.p95_ms):
        if a.only and a.only != name:
            continue
        masks = which = None
        if share:
            masks = np.random.default_rng(3).random((4, a.rows)) < share
            which = np.arange(len(queries)) % 4
        start = time.perf_counter()
        v = validate(Problem(base, queries, 10, "cosine", masks, which), targets, cost=cost)
        stem = a.out / f"{name}-{a.rows}x{a.dim}"
        stem.with_suffix(".md").write_text(validation_text(v), encoding="utf-8", newline="\n")
        stem.with_suffix(".json").write_text(json.dumps(v.as_dict(), indent=1), newline="\n")
        pick = v.recommendation.pick
        print(
            f"{name}: {v.outcome}, verdict_correct={v.verdict_correct}, regret={v.regret}, "
            f"pick={pick and pick.name}, best={v.true_best and v.true_best.name}, "
            f"{time.perf_counter() - start:.0f} s"
        )
