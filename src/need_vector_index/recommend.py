"""Measure on nested samples, predict the full size, pick the cheapest option that fits."""

from __future__ import annotations

import math
import platform
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

import numpy as np

from . import _native as nv
from .measure import (
    Point,
    Settings,
    build,
    ground_truth,
    measure_option,
    probe_scan,
    recall_per_query,
)
from .options import Option, default_options, memory_at
from .problem import CostModel, InputError, Problem, Targets

MIN_SAMPLE = 400


@dataclass
class Estimate:
    """An option at one search setting, at the full number of rows."""

    name: str
    family: str
    is_index: bool
    complexity: int
    effort: int
    recall: float
    recall_se: float
    mean_ms: float
    p95_ms: float
    qps: float
    build_s: float
    build_cpu_s: float
    memory_mb: float
    cost: float
    failures: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failures


@dataclass(frozen=True)
class Margins:
    """How far a prediction must clear a target. Zero when judging real full-size measurements."""

    recall_se: float = 1.0
    speed: float = 0.10


NO_MARGINS = Margins(0.0, 0.0)


@dataclass
class Recommendation:
    verdict: str  # not_needed | not_needed_but_cheaper | needed | impossible
    pick: Estimate | None
    best_without_index: Estimate | None
    estimates: list[Estimate]
    skipped: list[str]
    warnings: list[str]
    context: dict

    @property
    def need_index(self) -> bool | None:
        """None when nothing tested meets the targets."""
        return None if self.verdict == "impossible" else self.verdict == "needed"

    def as_dict(self) -> dict:
        return {**asdict(self), "need_index": self.need_index}


def power_law(rows, values, total: int, low: float, high: float) -> float:
    """Extend value ~ rows^slope from the largest sample, with the slope kept in [low, high]."""
    x, y = np.log(rows), np.log(np.maximum(values, 1e-9))
    slope = np.polyfit(x, y, 1)[0] if len(set(rows)) > 1 else (low + high) / 2
    return float(np.exp(y[-1] + np.clip(slope, low, high) * (math.log(total) - x[-1])))


def extend_recall(rows, recalls, total: int, trials: int) -> float:
    """Extend recall to `total` rows. It may fall but never rise.

    Models the odds of missing a neighbour as rows^slope with the slope in [0, 1]: the rows that can
    wrongly push ahead of a true neighbour grow at most in proportion to the data. Half a miss is
    added to each sample, so a recall of exactly 1 is treated as "too few misses to see".
    """
    if total == rows[-1]:
        return float(recalls[-1])
    miss = ((1 - np.asarray(recalls)) * trials + 0.5) / (trials + 1)
    x, y = np.log(rows), np.log(miss / (1 - miss))
    slope = np.clip(np.polyfit(x, y, 1)[0], 0.0, 1.0) if len(set(rows)) > 1 else 0.0
    z = y[-1] + slope * (math.log(total) - x[-1])
    return float(min(recalls[-1], 1 / (1 + math.exp(z))))


def scaled_recall(option, sample: Problem, total: int, settings: Settings) -> list[float] | None:
    """Recall of a scan with rerank, with the candidate budget shrunk to match the sample.

    In a sample holding a fraction f of the rows, a row's rank by approximate distance is about f
    times its rank in the full data. So "top k found among R candidates" at full size corresponds to
    "top k*f found among R*f" here. Using the full budget on a sample looks far too good: with a
    selective filter it can cover every matching row. When k*f is below 1, the sample's single
    nearest neighbour stands in, which is a harder case and so errs on the low side.
    """
    if option.family != "scan" or option["rerank"] == "none":
        return None
    f = sample.rows / total
    small = sample.with_k(max(1, round(sample.k * f)))
    truth = ground_truth(small, settings.threads)
    built, _, _ = build(option, small, settings)
    out = []
    for effort in option.efforts:
        factor = max(1, round(effort * sample.k * f / small.k))
        ids = built.search(small.queries, small.k, factor, small.filter_of, settings.threads)
        out.append(float(recall_per_query(small, truth, ids).mean()))
    return out


def judge(e: Estimate, targets: Targets, margins: Margins) -> list[str]:
    out = []
    recall = e.recall - margins.recall_se * e.recall_se
    if recall < targets.recall:
        out.append(f"recall {e.recall:.3f} is below {targets.recall:g}")
    if targets.p95_ms is not None and e.p95_ms * (1 + margins.speed) > targets.p95_ms:
        out.append(f"p95 {e.p95_ms:.3g} ms is over {targets.p95_ms:g} ms")
    if targets.qps is not None and e.qps < targets.qps * (1 + margins.speed):
        out.append(f"{e.qps:.3g} queries/s is under {targets.qps:g}")
    if targets.memory_mb is not None and e.memory_mb > targets.memory_mb:
        out.append(f"{e.memory_mb:.3g} MB is over {targets.memory_mb:g} MB")
    return out


def cheapest(estimates: list[Estimate], tie: float = 0.05) -> Estimate | None:
    """Lowest cost; among options within `tie` of it, the simplest one."""
    ok = [e for e in estimates if e.ok]
    if not ok:
        return None
    limit = min(e.cost for e in ok) * (1 + tie)
    return min((e for e in ok if e.cost <= limit), key=lambda e: (e.complexity, e.cost))


def make_estimate(option, point, memory, targets, cost, margins) -> Estimate:
    e = Estimate(
        name=option.name(point.effort),
        family=option.family,
        is_index=option.is_index,
        complexity=option.complexity,
        effort=point.effort,
        recall=point.recall,
        recall_se=point.recall_se,
        mean_ms=point.mean_ms,
        p95_ms=point.p95_ms,
        qps=point.qps,
        build_s=point.build_s,
        build_cpu_s=point.build_cpu_s,
        memory_mb=memory / 1e6,
        cost=cost.cost(point.mean_ms, point.build_cpu_s, memory, targets),
    )
    e.failures = judge(e, targets, margins)
    return e


def decide(estimates: list[Estimate]) -> tuple[str, Estimate | None, Estimate | None]:
    pick = cheapest(estimates)
    plain = cheapest([e for e in estimates if not e.is_index])
    if pick is None:
        return "impossible", None, None
    if plain is None:
        return "needed", pick, None
    return ("not_needed_but_cheaper" if pick.is_index else "not_needed"), pick, plain


def _predict(option, samples: list[list[Point]], total, sample, settings) -> list[Point]:
    """Full-size Points from the same option measured on growing samples."""
    rows = [points[0].rows for points in samples]
    trials = len(sample.queries) * sample.k
    scan = option.family == "scan"
    if scan and total > rows[-1]:
        row_bytes = max(1, memory_at(option, total, sample.dim, sample.kernel_metric) // total)
        timed_rows, timed, build_s, cpu_s = probe_scan(option, sample, total, row_bytes, settings)
        grow = total / timed_rows
    scaled = scaled_recall(option, sample, total, settings) if total > rows[-1] else None
    out = []
    for i, effort in enumerate(option.efforts):
        series = [points[i] for points in samples]
        last = series[-1]
        recall = extend_recall(rows, [p.recall for p in series], total, trials)
        if scaled:
            recall = min(recall, scaled[i])
        if total == rows[-1]:
            out.append(last)
        elif scan:
            mean, p95, qps = timed[effort]
            out.append(
                Point(
                    total, effort, recall, last.recall_se,
                    mean * grow, p95 * grow, qps / grow, build_s * grow, cpu_s * grow,
                )
            )  # fmt: skip
        else:

            def ahead(attr, low, high, series=series):
                return power_law(rows, [getattr(p, attr) for p in series], total, low, high)

            qps = 1 / power_law(rows, [1 / p.qps for p in series], total, 0.0, 1.0)
            out.append(
                Point(
                    total, effort, recall, last.recall_se,
                    ahead("mean_ms", 0.0, 1.0), ahead("p95_ms", 0.0, 1.0), qps,
                    ahead("build_s", 1.0, 1.5), ahead("build_cpu_s", 1.0, 1.5),
                )
            )  # fmt: skip
    return out


def sample_sizes(size: int, total: int) -> list[int]:
    if size == total:
        return [total]
    return sorted({max(MIN_SAMPLE // 2, size // 4), max(MIN_SAMPLE // 2, size // 2), size})


def describe_machine(settings: Settings) -> dict:
    return {
        "cpu": platform.processor() or platform.machine(),
        "system": f"{platform.system()} {platform.version()}",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "instruction_set": nv.best_isa(),
        "threads": settings.threads,
    }


def recommend(
    problem: Problem,
    targets: Targets,
    *,
    total_rows: int | None = None,
    sample_rows: int | None = None,
    cost: CostModel | None = None,
    options: list[Option] | None = None,
    settings: Settings | None = None,
    margins: Margins | None = None,
    prune: bool = True,
    progress: Callable[[str], None] = lambda _: None,
) -> Recommendation:
    """Say whether this workload needs a vector index and what to use.

    total_rows:  size to plan for, when it is larger than the data given.
    sample_rows: rows to measure on. Default: everything up to 20,000 rows, else a tenth of the
                 data, between 20,000 and 200,000 rows.
    """
    cost, settings, margins = cost or CostModel(), settings or Settings(), margins or Margins()
    options = default_options() if options is None else options
    total = total_rows or problem.rows
    if total < problem.rows:
        raise InputError(f"total_rows ({total}) is smaller than the data given ({problem.rows})")
    size = sample_rows or min(problem.rows, min(200_000, max(20_000, problem.rows // 10)))
    if size > problem.rows:
        raise InputError(f"sample_rows ({size}) is larger than the data given ({problem.rows})")
    if size < total and size < MIN_SAMPLE:
        raise InputError(f"a sample needs at least {MIN_SAMPLE} rows, got {size}")
    sizes = sample_sizes(size, total)
    if problem.k > sizes[0]:
        raise InputError(f"k={problem.k} is larger than the smallest sample ({sizes[0]} rows)")

    warnings = []
    if len(problem.queries) < 100:
        warnings.append(
            f"Only {len(problem.queries)} queries: recall and p95 are rough. Use 200 or more."
        )
    skipped, live = [], []
    for option in options:
        mb = memory_at(option, total, problem.dim, problem.kernel_metric) / 1e6
        if prune and targets.memory_mb is not None and mb > targets.memory_mb:
            skipped.append(f"{option.label}: needs {mb:.4g} MB, over the memory target")
        else:
            live.append(option)

    order = np.random.default_rng(settings.seed).permutation(problem.rows)
    subsets = [problem if s == problem.rows else problem.subset(np.sort(order[:s])) for s in sizes]
    truths = [ground_truth(s, settings.threads) for s in subsets]
    if problem.masks is not None:
        thin = int((truths[-1].count < problem.k).sum())
        if thin:
            warnings.append(
                f"{thin} of {len(problem.queries)} queries match fewer than k rows in the sample, "
                "so their recall is judged on fewer results."
            )
    estimates = []
    for option in live:
        progress(option.label)
        # A scan's speed at full size comes from probe_scan, so samples only need its recall.
        timing = option.is_index or size == total
        samples = [
            measure_option(option, s, t, settings, timing)
            for s, t in zip(subsets, truths, strict=True)
        ]
        memory = memory_at(option, total, problem.dim, problem.kernel_metric)
        for point in _predict(option, samples, total, subsets[-1], settings):
            estimates.append(make_estimate(option, point, memory, targets, cost, margins))

    verdict, pick, plain = decide(estimates)
    context = {
        "rows": total,
        "measured_rows": sizes,
        "extrapolated": size < total,
        "dim": problem.dim,
        "queries": len(problem.queries),
        "k": problem.k,
        "metric": problem.metric,
        "filtered_queries": 0 if problem.filter_of is None else int((problem.filter_of >= 0).sum()),
        "targets": asdict(targets),
        "cost_model": asdict(cost),
        "machine": describe_machine(settings),
    }
    return Recommendation(verdict, pick, plain, estimates, skipped, warnings, context)
