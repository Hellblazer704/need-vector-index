"""Check sample-based advice at full size on Wikipedia passages, with filters from their metadata.

Data (Apache-2.0): Simple English Wikipedia embedded with Cohere multilingual-22-12, 768 dimensions.
The first 1.5 GB of the CSV holds more than enough rows:
    curl -L -r 0-1500000000 -o data/wiki.csv https://huggingface.co/datasets/timescale/\
wikipedia-22-12-simple-embeddings/resolve/0a929ebdbfdd9d7a87d61450d9154575c67cbda6/wiki.csv

    python benchmarks/wiki_validation.py data/wiki.csv [--filtered]

Uses the same targets as glove_validation.py. Queries are 300 passages held out at random.
"""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from glove_validation import run

from need_vector_index import Problem, build_filters


def load(path, rows, queries, filtered):
    csv.field_size_limit(1 << 24)
    total = rows + queries
    vectors, meta = np.empty((total, 768), np.float32), []
    with open(path, encoding="utf-8", newline="") as f:
        for i, row in zip(range(total), csv.DictReader(f), strict=False):
            vectors[i] = np.fromstring(row["embedding"][1:-1], np.float32, sep=",")
            meta.append(json.loads(row["meta"]))
    if len(meta) < total:
        raise SystemExit(f"the file holds only {len(meta)} rows; download more of it")
    order = np.random.default_rng(0).permutation(total)
    base, held = order[:rows], order[rows:]
    if not filtered:
        return Problem(vectors[base], vectors[held], 10, "ip")
    columns = {
        name: np.array([float(meta[i][name]) for i in base]) for name in ("langs", "paragraph_id")
    }
    specs = []
    for n, i in enumerate(held):  # four kinds of query, in turn
        langs = float(meta[i]["langs"])
        specs.append(
            [
                {"langs": langs},
                {"paragraph_id": 0.0},
                {"langs": langs, "paragraph_id": {"<=": 1}},
                {},
            ][n % 4]
        )
    masks, which = build_filters(columns, specs, rows, queries)
    return Problem(vectors[base], vectors[held], 10, "ip", masks, which)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("data", type=Path)
    a.add_argument("--rows", type=int, default=120_000)
    a.add_argument("--queries", type=int, default=300)
    a.add_argument("--filtered", action="store_true")
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()
    problem = load(a.data, a.rows, a.queries, a.filtered)
    run(problem, f"wiki-{a.rows}" + ("-filtered" if a.filtered else ""), a.out)
