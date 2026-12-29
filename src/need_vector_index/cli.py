"""Command line: need-vector-index check | validate | info"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from . import _native as nv
from .data import build_filters, load_filters, load_metadata, load_vectors
from .measure import Settings
from .options import default_options, faiss_available
from .problem import CostModel, InputError, Problem, Targets
from .recommend import recommend
from .report import recommendation_text, validation_text
from .validate import validate


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="need-vector-index",
        description="Find out whether your embeddings need a vector index, and what to use.",
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("info", help="show the CPU features and libraries in use")
    for name, text in (
        ("check", "recommend an option for your data and targets"),
        ("validate", "recommend from a sample, then run everything at full size and compare"),
    ):
        c = sub.add_parser(name, help=text)
        c.add_argument("embeddings", help=".npy or .fvecs file, one row per item")
        c.add_argument("queries", help=".npy or .fvecs file, one row per query")
        c.add_argument("--k", type=int, default=10)
        c.add_argument("--metric", choices=["cosine", "ip", "l2"], default="cosine")
        c.add_argument("--metadata", help=".csv or .npz with one value per embedding")
        c.add_argument("--filters", help=".jsonl with one filter object per query")
        g = c.add_argument_group("targets")
        g.add_argument("--recall", type=float, default=0.95, help="recall@k (default 0.95)")
        g.add_argument("--p95-ms", type=float, help="95th percentile latency, milliseconds")
        g.add_argument("--qps", type=float, help="queries per second on this machine")
        g.add_argument("--memory-mb", type=float, help="memory for vectors and index, MB")
        g = c.add_argument_group("cost")
        g.add_argument("--load-qps", type=float, help="average load (default: --qps, else 1)")
        g.add_argument("--rebuilds-per-day", type=float, default=1.0)
        g.add_argument("--gb-per-core", type=float, default=8.0, help="GB of RAM worth one core")
        g = c.add_argument_group("running")
        if name == "check":
            g.add_argument("--total-rows", type=int, help="plan for this many rows")
            g.add_argument("--sample-rows", type=int, help="rows to measure on")
        else:
            g.add_argument("--fraction", type=float, default=0.1, help="sample size (default 0.1)")
        g.add_argument("--threads", type=int, default=4)
        g.add_argument("--no-faiss", action="store_true")
        g.add_argument("--report", type=Path, help="also write the report to this .md file")
        g.add_argument("--json", type=Path, help="write full results to this .json file")
        g.add_argument("--quiet", action="store_true", help="no progress messages")
    return p


def _problem(a) -> Problem:
    base, queries = load_vectors(a.embeddings, "embeddings"), load_vectors(a.queries, "queries")
    if bool(a.metadata) != bool(a.filters):
        raise InputError("--metadata and --filters must be given together")
    masks = filter_of = None
    if a.metadata:
        columns, specs = load_metadata(a.metadata), load_filters(a.filters)
        masks, filter_of = build_filters(columns, specs, len(base), len(queries))
    return Problem(base, queries, a.k, a.metric, masks, filter_of)


def _info() -> str:
    faiss = "not installed (pip install need-vector-index[faiss])"
    if faiss_available():
        import faiss as module

        faiss = module.__version__
    return (
        f"need-vector-index {__version__}\nkernels: {nv.best_isa()} "
        f"(available: {', '.join(nv.supported_isas())})\nhnswlib: 0.8.0 (bundled)\nfaiss: {faiss}"
    )


def main(argv: list[str] | None = None) -> int:
    """Exit codes: 0 done, 1 nothing fits or the pick failed validation, 2 bad input."""
    a = _parser().parse_args(argv)
    if a.command == "info":
        print(_info())
        return 0
    try:
        if a.threads < 1:
            raise InputError("--threads must be at least 1")
        targets = Targets(a.recall, a.p95_ms, a.qps, a.memory_mb)
        common = {
            "cost": CostModel(a.gb_per_core, a.rebuilds_per_day, a.load_qps),
            "options": default_options(False if a.no_faiss else None),
            "settings": Settings(threads=a.threads),
            "progress": (lambda _: None) if a.quiet else (lambda s: print(s, file=sys.stderr)),
        }
        problem = _problem(a)
        if a.command == "check":
            result = recommend(
                problem, targets, total_rows=a.total_rows, sample_rows=a.sample_rows, **common
            )
            text, good = recommendation_text(result), result.verdict != "impossible"
        else:
            if not 0 < a.fraction < 1:
                raise InputError("--fraction must be between 0 and 1")
            result = validate(problem, targets, fraction=a.fraction, **common)
            text = validation_text(result)
            good = result.outcome in ("best", "costlier", "undecided", "agreed_impossible")
        print(text)
        if a.report:
            a.report.write_text(text, encoding="utf-8")
        if a.json:
            a.json.write_text(json.dumps(result.as_dict(), indent=2), encoding="utf-8")
    except InputError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
