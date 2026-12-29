"""Compare recall predicted from a 10% sample with recall at full size. No timings, so any machine
load is fine.

    python benchmarks/recall_check.py dbpedia data/dbpedia/train-00000.parquet [--filtered]
    python benchmarks/recall_check.py synthetic --seed 21
"""

import argparse
import json
from pathlib import Path

import numpy as np

from need_vector_index import Problem, Settings, default_options
from need_vector_index.measure import ground_truth, measure_option
from need_vector_index.recommend import _predict, sample_sizes


def synthetic(seed):
    """A shape drawn from the seed, so that no one picks it by hand."""
    rng = np.random.default_rng(seed)
    d, inner = int(rng.choice([64, 128, 256])), int(rng.choice([12, 24, 48]))
    clusters, spread = int(rng.choice([20, 300, 3000])), float(rng.uniform(0.4, 1.2))
    n = 30_400
    x = rng.normal(size=(clusters, inner))[rng.integers(clusters, size=n)]
    x = x + spread * rng.normal(size=(n, inner))
    x = (x @ rng.normal(size=(inner, d)) + 0.5 * rng.normal(size=(n, d))).astype(np.float32)
    print(f"{d} dimensions ({inner} inner), {clusters} clusters, spread {spread:.2f}")
    return Problem(x[:30_000], x[30_000:], 10, "cosine")


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("data", choices=["dbpedia", "synthetic"])
    a.add_argument("path", nargs="?")
    a.add_argument("--filtered", action="store_true")
    a.add_argument("--seed", type=int, default=0)
    a.add_argument("--threads", type=int, default=2)
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()
    if a.data == "dbpedia":
        from dbpedia import load

        problem, tag = load(a.path, a.filtered), "dbpedia" + ("-filtered" if a.filtered else "")
    else:
        problem, tag = synthetic(a.seed), f"synthetic-{a.seed}"
    if problem.masks is not None:
        share = problem.masks.mean(1)[problem.filter_of[problem.filter_of >= 0]]
        print(
            f"filters match {share.min():.2%} to {share.max():.1%}, median {np.median(share):.2%}"
        )
    settings = Settings(threads=a.threads)
    order = np.random.default_rng(0).permutation(problem.rows)
    sizes = sample_sizes(problem.rows // 10, problem.rows)
    subsets = [problem.subset(np.sort(order[:s])) for s in sizes]
    truths = [ground_truth(s, a.threads) for s in subsets]
    truth = ground_truth(problem, a.threads)
    rows = []
    for option in default_options():
        samples = [
            measure_option(option, s, t, settings, timing=False)
            for s, t in zip(subsets, truths, strict=True)
        ]
        guess = _predict(option, samples, problem.rows, subsets[-1], settings, timing=False)
        full = measure_option(option, problem, truth, settings, timing=False)
        for g, f in zip(guess, full, strict=True):
            rows.append(
                [option.name(g.effort), g.recall, g.recall - g.recall_se, g.recall_high, f.recall]
            )
            name, mid, low, high, real = rows[-1]
            print(
                f"{name:42s} {low:.3f} {mid:.3f} {high:.3f} | {real:.3f}  {mid - real:+.3f}",
                flush=True,
            )
    (a.out / f"recall-{tag}.json").write_text(json.dumps(rows))
