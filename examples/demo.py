"""A two-minute tour: the same 20,000 vectors, three workloads, and different answers.

    python examples/demo.py

The vectors are synthetic. The answers depend on your machine, which is the point of measuring.
"""

import numpy as np

from need_vector_index import (
    CostModel,
    Problem,
    Settings,
    Targets,
    build_filters,
    default_options,
    recommend,
)

ROWS, DIM, QUERIES = 20_000, 128, 100
rng = np.random.default_rng(0)
centres = rng.normal(size=(200, DIM))


def vectors(n):
    return (centres[rng.integers(200, size=n)] + 0.7 * rng.normal(size=(n, DIM))).astype("f4")


base, queries = vectors(ROWS), vectors(QUERIES)
year = rng.integers(2000, 2026, size=ROWS).astype(float)
masks, which = build_filters({"year": year}, [{"year": 2020}] * QUERIES, ROWS, QUERIES)

plain = Problem(base, queries, k=10)
filtered = Problem(base, queries, k=10, masks=masks, filter_of=which)
workloads = [
    ("A small internal tool: 1 query/s, 50 ms is fine", plain, Targets(0.95, p95_ms=50), 1),
    ("The same data in a busy service: 5,000 queries/s", plain, Targets(0.95, p95_ms=50), 5000),
    ("Busy, but every query filters on one year", filtered, Targets(0.95, p95_ms=50), 5000),
]
settings = Settings(repeats=1, min_qps_seconds=0.05)
for title, problem, targets, load in workloads:
    r = recommend(
        problem,
        targets,
        cost=CostModel(load_qps=load),
        options=default_options(use_faiss=False),
        settings=settings,
    )
    print(f"\n{title}\n  verdict: {r.verdict}")
    for label, e in (("use", r.pick), ("best without an index", r.best_without_index)):
        if e:
            print(
                f"  {label}: {e.name} (recall {e.recall:.3f}, p95 {e.p95_ms:.2f} ms, "
                f"{e.memory_mb:.1f} MB, cost {e.cost:.4f})"
            )
