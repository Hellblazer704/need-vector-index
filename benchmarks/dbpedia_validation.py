"""Check sample-based advice at full size on real text embeddings (see dbpedia.py for the data).

    python benchmarks/dbpedia_validation.py data/dbpedia/train-00000.parquet [--filtered]

Uses the same targets as glove_validation.py.
"""

import argparse
from pathlib import Path

from dbpedia import load
from glove_validation import run

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("data", type=Path)
    a.add_argument("--filtered", action="store_true")
    a.add_argument("--out", type=Path, default=Path("runs"))
    a = a.parse_args()
    run(load(a.data, a.filtered), "dbpedia" + ("-filtered" if a.filtered else ""), a.out)
