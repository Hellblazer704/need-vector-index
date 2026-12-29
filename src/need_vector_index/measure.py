"""Run options and record recall, latency, throughput, build time."""

from __future__ import annotations

import math
import time
from dataclasses import asdict, dataclass

import numpy as np

from . import _native as nv
from .options import Built, Option, memory_at
from .problem import Problem


@dataclass(frozen=True)
class Settings:
    threads: int = 4  # for throughput and for building
    repeats: int = 3  # latency passes; each query keeps its median
    min_qps_seconds: float = 0.2
    probe_mb: int = 256  # how much data the scan-speed probe may allocate
    noise_rounds: int = 16  # how long to watch how much timings wander
    seed: int = 0


@dataclass
class Point:
    """One option at one search setting on one number of rows."""

    rows: int
    effort: int
    recall: float
    recall_se: float
    mean_ms: float
    p95_ms: float
    qps: float
    build_s: float
    build_cpu_s: float
    distances: np.ndarray | None = None  # computations each query needed (HNSW only)
    recall_high: float = 0.0  # best case for a prediction; the recall itself when measured

    def __post_init__(self):
        self.recall_high = max(self.recall_high, self.recall)

    def as_dict(self):
        return asdict(self)


@dataclass
class Truth:
    """Exact answers, kept as the k-th best distance so that ties count as correct."""

    kth: np.ndarray
    count: np.ndarray


def _distances(problem: Problem, ids: np.ndarray) -> np.ndarray:
    """Distances of returned ids; missing ids (-1) are infinitely far."""
    out = np.full(ids.shape, np.inf)
    for i, row in enumerate(ids):
        found = row[row >= 0]
        rows = problem.base[found].astype(np.float64)
        q = problem.queries[i].astype(np.float64)
        dist = ((rows - q) ** 2).sum(1) if problem.kernel_metric == "l2" else -(rows @ q)
        out[i, : len(found)] = dist
    return out


def ground_truth(problem: Problem, threads: int) -> Truth:
    index = nv.ScanIndex(problem.base, problem.kernel_metric, "f32")
    filters = [] if problem.masks is None else [nv.RowFilter(m) for m in problem.masks]
    ids = index.search(problem.queries, problem.k, 1, filters, problem.filter_of, threads)
    count = (ids >= 0).sum(1)
    dist = _distances(problem, ids)
    kth = np.where(np.isfinite(dist), dist, -np.inf).max(1)
    return Truth(kth, count)


def recall_per_query(problem: Problem, truth: Truth, ids: np.ndarray) -> np.ndarray:
    """Share of the true top k found. Queries whose filter matches no rows are left out."""
    some = truth.count > 0
    kth = np.where(some, truth.kth, 0.0)
    limit = kth + 1e-5 * (1 + np.abs(kth))
    good = (_distances(problem, ids) <= limit[:, None]).sum(1)
    return np.minimum(good[some] / truth.count[some], 1.0)


def time_queries(built: Built, problem: Problem, effort: int, settings: Settings):
    """(mean ms, p95 ms, qps). Latency is one query per call on one thread."""
    q, k, f = problem.queries, problem.k, problem.filter_of
    built.search(q[:50], k, effort, None if f is None else f[:50])  # warm up
    ns = np.empty((settings.repeats, len(q)))
    for r in range(settings.repeats):
        for i in range(len(q)):
            one, which = q[i : i + 1], None if f is None else f[i : i + 1]
            start = time.perf_counter_ns()
            built.search(one, k, effort, which)
            ns[r, i] = time.perf_counter_ns() - start
    ms = np.median(ns, axis=0) / 1e6
    done, start = 0, time.perf_counter()
    while True:
        built.search(q, k, effort, f, settings.threads)
        done += len(q)
        elapsed = time.perf_counter() - start
        if elapsed >= settings.min_qps_seconds:
            break
    return float(ms.mean()), float(np.percentile(ms, 95)), done / elapsed


def timing_noise(rounds: int, calls: int = 100) -> float:
    """How much this machine's timings wander: 1.25 means about 25% either way.

    Times the same scan again and again. Laptops with fast and slow cores, and busy machines, can
    disagree with themselves by more than any prediction error, and no model can remove that.
    """
    rng = np.random.default_rng(0)
    base = rng.normal(size=(20_000, 128)).astype(np.float32)
    query = rng.normal(size=(1, 128)).astype(np.float32)
    index = nv.ScanIndex(base, "ip", "i8")
    p95 = []
    for _ in range(rounds):
        ns = np.empty(calls)
        for i in range(calls):
            start = time.perf_counter_ns()
            index.search(query, 10)
            ns[i] = time.perf_counter_ns() - start
        p95.append(np.percentile(ns, 95))
        time.sleep(0.05)  # let the scheduler move us, as it will between options
    low, high = np.percentile(p95, [10, 90])
    return float(np.clip(math.sqrt(high / low), 1.0, 2.0))


def build(option: Option, problem: Problem, settings: Settings) -> tuple[Built, float, float]:
    """(built, wall seconds, CPU seconds)."""
    wall, cpu = time.perf_counter(), time.process_time()
    built = Built(option, problem.base, problem.kernel_metric, settings.threads)
    wall, cpu = time.perf_counter() - wall, time.process_time() - cpu
    cpu = cpu or wall  # the CPU clock ticks every 16 ms on Windows, so short builds can read 0
    built.set_filters(problem.masks)
    return built, wall, cpu


def measure_option(
    option: Option,
    problem: Problem,
    truth: Truth,
    settings: Settings,
    timing: bool = True,
) -> list[Point]:
    built, build_s, build_cpu_s = build(option, problem, settings)
    points = []
    for effort in option.efforts:
        ids = built.search(problem.queries, problem.k, effort, problem.filter_of, settings.threads)
        recall = recall_per_query(problem, truth, ids)
        if not len(recall):
            raise ValueError("no query has any matching rows, so recall is undefined")
        mean_ms, p95_ms, qps = (
            time_queries(built, problem, effort, settings) if timing else (math.nan,) * 3
        )
        work = None
        if timing and option.family in ("hnswlib", "faiss_hnsw"):
            work = built.count_distances(problem.queries, problem.k, effort, problem.filter_of)
        se = float(recall.std() / math.sqrt(len(recall)))
        points.append(
            Point(
                problem.rows, effort, float(recall.mean()), se,
                mean_ms, p95_ms, qps, build_s, build_cpu_s, work,
            )
        )  # fmt: skip
    return points


def random_read_ns(option: Option, rows: int, problem: Problem, settings: Settings) -> float:
    """What one distance costs, without bookkeeping, in a graph of `rows` rows (up to probe_mb)."""
    row_bytes = memory_at(option, rows, problem.dim, problem.kernel_metric) // rows
    rows = max(1, min(rows, settings.probe_mb * 1_000_000 // row_bytes))
    visits = max(2_000, min(50_000, 25_000_000 // problem.dim // 8))
    return nv.random_read_ns(rows, row_bytes, problem.dim, visits, settings.seed)


def probe_scan(option: Option, sample: Problem, total: int, row_bytes: int, settings: Settings):
    """Time a scan at (or near) the full size by repeating the sample's rows.

    A scan reads every allowed row whatever the values are, so its speed depends on size, not
    content. Repeating the sample therefore shows the real cost, including falling out of the CPU
    cache, which a small sample hides. Returns (rows timed, mean ms, p95 ms, qps, build s, cpu s).
    """
    rows = max(sample.rows, min(total, settings.probe_mb * 1_000_000 // row_bytes))
    tiled = sample.subset(np.arange(rows) % sample.rows)
    built, build_s, cpu_s = build(option, tiled, settings)
    timed = {e: time_queries(built, tiled, e, settings) for e in option.efforts}
    return rows, timed, build_s, cpu_s
