"""Check sample-based advice against full-size runs on real vectors (GloVe, 100 dimensions).

Get the data (485 MB; a prefix also works, because the rows are stored first and in random order):
    curl -L -o data/glove/glove-100-angular.hdf5 https://ann-benchmarks.com/glove-100-angular.hdf5
Needs `pip install h5py`. Queries are rows held out from the base vectors.
"""

import argparse
import json
import time
from pathlib import Path

import numpy as np

from need_vector_index import CostModel, Problem, Targets, validate_many, validation_text

# Fixed before any GloVe timing was seen. "tight" and "throughput" are meant to need an index.
CASES = {
    "relaxed": (Targets(recall=0.95, p95_ms=50), CostModel(load_qps=1)),
    "tight": (Targets(recall=0.90, p95_ms=1), CostModel(load_qps=100)),
    "throughput": (Targets(recall=0.90, qps=5000), CostModel(load_qps=1000)),
}


def load(path, rows, queries, offset=0):
    import h5py  # here, because dbpedia_validation.py uses this file without it

    with h5py.File(path, "r") as f:
        block = f["train"][offset : offset + rows + queries]
    if not np.abs(block).sum(axis=1).all():
        raise SystemExit("the file holds fewer rows than asked for; download more of it")
    return block[:rows], block[rows:]


def run(problem, tag, out):
    """Measure once, judge every case, and write one report per case."""
    start = time.perf_counter()
    note = lambda s: print(f"{time.perf_counter() - start:6.0f} s  {s}", flush=True)  # noqa: E731
    results = validate_many(problem, list(CASES.values()), progress=note)
    for name, v in zip(CASES, results, strict=True):
        stem = out / f"{tag}-{name}"
        Path(f"{stem}.md").write_text(validation_text(v), encoding="utf-8", newline="\n")
        Path(f"{stem}.json").write_text(json.dumps(v.as_dict(), indent=1), newline="\n")
        rec = v.recommendation
        note(
            f"{name}: said {rec.verdict}, truth {v.true_verdict}, {v.outcome}, regret={v.regret}, "
            f"pick={rec.pick and rec.pick.name}, best={v.true_best and v.true_best.name}"
        )


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("data", type=Path)
    a.add_argument("--rows", type=int, default=300_000)
    a.add_argument("--queries", type=int, default=300)
    a.add_argument("--offset", type=int, default=0, help="skip this many rows")
    a.add_argument("--filter-share", type=float, help="each query may see this share of the rows")
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()
    base, queries = load(a.data, a.rows, a.queries, a.offset)
    masks = which = None
    if a.filter_share:  # GloVe has no metadata, so the filters are random
        masks = np.random.default_rng(3).random((4, a.rows)) < a.filter_share
        which = np.arange(a.queries) % 4
    tag = f"glove-{a.rows}" + (f"-from{a.offset}" if a.offset else "")
    tag += f"-filter{a.filter_share:g}" if a.filter_share else ""
    run(Problem(base, queries, 10, "cosine", masks, which), tag, a.out)
