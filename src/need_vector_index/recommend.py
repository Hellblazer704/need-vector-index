"""Measure on nested samples, predict the full size, pick the cheapest option that fits."""

from __future__ import annotations

import math
import platform
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace

import numpy as np

from . import _native as nv
from .measure import (
    Point,
    Settings,
    build,
    ground_truth,
    measure_option,
    probe_scan,
    random_read_ns,
    recall_per_query,
    time_queries,
    timing_noise,
)
from .options import Option, default_options, ivf_lists, memory_at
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
    recall_high: float
    failures: list[str] = field(default_factory=list)
    borderline: bool = False  # not a clear pass, but within the known error of passing

    @property
    def ok(self) -> bool:
        return not self.failures


@dataclass(frozen=True)
class Margins:
    """How far a prediction must clear a target. Zero when judging real full-size measurements.

    forecast() measures how much timings wander on this machine, and raises `speed` to match.
    """

    recall_se: float = 1.0
    speed: float = 0.10
    # For HNSW predicted at a size that was not run. On data not used for development its p95 was
    # up to 1.67 times the prediction, and 1.35 times it for the one pick that failed because of it.
    predicted_graph_speed: float = 0.35


NO_MARGINS = Margins(0.0, 0.0, 0.0)


@dataclass
class Recommendation:
    verdict: str  # not_needed | not_needed_but_cheaper | needed | too_close | impossible
    pick: Estimate | None
    best_without_index: Estimate | None
    estimates: list[Estimate]
    skipped: list[str]
    warnings: list[str]
    context: dict

    @property
    def near_misses(self) -> list[Estimate]:
        """Options within the known error of the targets that would cost less than the pick."""
        limit = self.pick.cost if self.pick else math.inf
        near = [e for e in self.estimates if e.borderline and e.cost < limit]
        return sorted(near, key=lambda e: e.cost)

    @property
    def need_index(self) -> bool | None:
        """None when nothing tested meets the targets, or when it is too close to call.

        True without a pick means that no plain scan will do, and that an index may not either.
        """
        if self.verdict in ("impossible", "too_close"):
            return None
        return self.verdict == "needed"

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


def scaled_recall(
    option, sample: Problem, total: int, settings: Settings
) -> list[tuple[float, float]] | None:
    """(low, high) recall of a scan with rerank, with the candidate budget shrunk to the sample.

    In a sample holding a fraction f of the rows, a row's rank by approximate distance is about f
    times its rank in the full data. So "top k found among R candidates" at full size corresponds to
    "top k*f found among R*f" here. Using the full budget on a sample looks far too good: with a
    selective filter it can cover every matching row.

    When k*f is below 1, the sample's single nearest neighbour stands in for the k-th one of the
    full data. The k-th is the hardest to find, so that alone is a low estimate. The j-th neighbour
    has R/j candidates per place instead of R/k, so averaging over budgets of R*f*k/j gives a second
    one. It is high, because it ignores that nearer neighbours are also packed closer together.
    """
    if option.family != "scan" or option["rerank"] == "none":
        return None
    f = sample.rows / total
    small = sample.with_k(max(1, round(sample.k * f)))
    truth = ground_truth(small, settings.threads)
    built, _, _ = build(option, small, settings)

    def found(factor):
        ids = built.search(small.queries, small.k, factor, small.filter_of, settings.threads)
        return float(recall_per_query(small, truth, ids).mean())

    out = []
    for effort in option.efforts:
        factor = max(1, round(effort * sample.k * f / small.k))
        low = high = found(factor)
        if small.k == 1:
            high = sum(found(max(1, round(factor / part))) for part in (1 / 8, 3 / 8, 5 / 8, 7 / 8))
            high /= 4
        out.append((low, max(low, high)))
    return out


def extend_graph_recall(rows, recalls, total: int, trials: int) -> tuple[float, float, float]:
    """(low, expected, high) recall of an HNSW graph at `total` rows.

    On a small sample the candidate pool (ef) covers a good share of the graph, so recall drops fast
    as rows are added. The drop then slows down. Carrying on at the latest rate is therefore a lower
    bound in practice and no further drop is an upper one. Half the rate was the best of the rules
    tried on development data; it is a rule of thumb, not a law.
    """
    miss = ((1 - np.asarray(recalls[-2:])) * trials + 0.5) / (trials + 1)
    z = np.log(miss / (1 - miss))
    last = float(recalls[-1])
    if len(rows) < 2:
        return last, last, last
    rate = np.clip((z[1] - z[0]) / math.log(rows[-1] / rows[-2]), 0.0, 1.0)
    grow = math.log(total / rows[-1])
    low, expected = (min(last, 1 / (1 + math.exp(z[1] + part * rate * grow))) for part in (1, 0.5))
    return low, expected, last


def extend_graph_speed(
    rows, series: list[Point], total: int, near_ns: float, far_ns: float, share=None
):
    """(mean ms, p95 ms) of an HNSW search at `total` rows: distances computed x cost of each.

    The cost of a distance grows once the graph outgrows the CPU cache, which a small sample cannot
    show. So it is measured, with random reads at both sizes. What a distance costs beyond the read,
    such as keeping the candidate list, is taken as fixed.

    The count barely grows for most queries, and is extended at half the latest rate, as for recall.
    `share` is the part of the rows each query's filter allows, for an index that keeps walking
    until it has found enough of them. With a selective filter that can take most of a sample, and
    a larger graph gives it more to visit. Those queries grow in step with the data, up to the count
    at which they would have found enough. They make up the slow tail, so counts are extended one by
    one.
    """
    last = series[-1]
    now = last.distances
    rate = np.zeros(len(now))
    limit = np.full(len(now), float(total))
    if len(rows) > 1:
        before = np.median(series[-2].distances)
        typical = math.log(np.median(now) / before) / math.log(rows[-1] / rows[-2])
        rate += float(np.clip(typical, 0.0, 1.0)) / 2
    if share is not None:
        swept = (share < 1) & (now > rows[-1] / 2)
        rate[swept] = 1.0
        if not swept.all():
            per_find = np.median((now * share)[~swept])  # distances per allowed row
            limit[swept] = np.maximum(now, per_find / np.maximum(share, 1e-9))[swept]
    then = np.minimum(now * (total / rows[-1]) ** rate, np.minimum(limit, total))
    cost = last.mean_ms / now.mean()
    grown = cost + max(0.0, far_ns - near_ns) / 1e6
    # How much the timed tail exceeds what the counts explain.
    tail = last.p95_ms / (np.percentile(now, 95) * cost)
    return float(then.mean() * grown), float(np.percentile(then, 95) * grown * tail)


@dataclass
class IvfForecast:
    recall: list[float]
    doubt: list[float]
    speed: list[tuple[float, float, float]]  # mean ms, p95 ms, qps; empty without timing


def forecast_ivf(option, sample: Problem, total: int, settings: Settings, timing=True):
    """Predict IVF from indexes that have as many lists as the full-size one will have.

    The number of lists grows with the data. An index sized for the sample has fewer lists, so a
    given nprobe covers a larger share of the rows and recall looks too good. With the full-size
    list count there are only a few sample rows per list, and a row that helped place its own
    centroid is too easy to find. So centroids are trained on one half of the sample and searched
    over the other half, both ways round, with k shrunk to match as in scaled_recall.

    What is left is still an estimate. Doubt is the recall lost with half the probes, so an option
    passes only if it would survive the full index being twice as hard to search.
    """
    lists = ivf_lists(option, total)
    halves = [sample.subset(np.arange(i, sample.rows, 2)) for i in (0, 1)]
    used = max(1, min(lists, halves[1].rows // 2))
    fixed = replace(option, params=(("lists", used),))
    # Too small a sample for that many lists: probe the same share of them instead.
    probes = [max(1, round(e * used / lists)) for e in option.efforts]
    levels = sorted({q for p in probes for q in (p, max(1, p // 2))})
    totals = dict.fromkeys(levels, 0.0)
    for train, rows in (halves, halves[::-1]):
        small = rows.with_k(max(1, round(rows.k * rows.rows / total)))
        truth = ground_truth(small, settings.threads)
        built, _, _ = build(fixed, train, settings)
        built.replace_rows(small.base, small.masks)
        for q in levels:
            ids = built.search(small.queries, small.k, q, small.filter_of, settings.threads)
            totals[q] += float(recall_per_query(small, truth, ids).mean()) / 2
    recall = [totals[p] for p in probes]
    doubt = [max(0.0, totals[p] - totals[max(1, p // 2)]) for p in probes]
    out = IvfForecast(recall, doubt, [])
    if not timing:
        return out
    built, _, _ = build(fixed, sample, settings)
    # Time the same lists with the sample's rows repeated towards full size, then extend linearly:
    # the work is a fixed scan of the centroids plus a share of the rows.
    near = [time_queries(built, sample, p, settings) for p in probes]
    row_bytes = memory_at(option, total, sample.dim, sample.kernel_metric) // total
    rows = max(sample.rows, min(total, settings.probe_mb * 1_000_000 // row_bytes))
    tiled = sample.subset(np.arange(rows) % sample.rows)
    built.replace_rows(tiled.base, tiled.masks)
    far = [time_queries(built, tiled, p, settings) for p in probes]
    reach = (total - rows) / (rows - sample.rows) if rows > sample.rows else 0.0

    def ahead(a, b):
        return b + max(b - a, 0.0) * reach

    for a, b in zip(near, far, strict=True):
        out.speed.append((ahead(a[0], b[0]), ahead(a[1], b[1]), 1 / ahead(1 / a[2], 1 / b[2])))
    return out


def judge(e: Estimate, targets: Targets, margins: Margins, hopeful: bool = False) -> list[str]:
    """Reasons an option does not clearly pass. With hopeful, reasons it cannot pass even so."""
    recall = e.recall_high if hopeful else e.recall - margins.recall_se * e.recall_se
    speed = 1 / (1 + margins.speed) if hopeful else 1 + margins.speed
    out = []
    if recall < targets.recall:
        out.append(
            f"recall {e.recall:.3f} is {_side(e.recall < targets.recall)} {targets.recall:g}"
        )
    if targets.p95_ms is not None and e.p95_ms * speed > targets.p95_ms:
        out.append(
            f"p95 {e.p95_ms:.3g} ms is {_side(e.p95_ms > targets.p95_ms, 'over')} "
            f"{targets.p95_ms:g} ms"
        )
    if targets.qps is not None and e.qps < targets.qps * speed:
        out.append(
            f"{e.qps:.3g} queries/s is {_side(e.qps < targets.qps, 'under')} {targets.qps:g}"
        )
    if targets.memory_mb is not None and e.memory_mb > targets.memory_mb:
        out.append(f"{e.memory_mb:.3g} MB is over {targets.memory_mb:g} MB")
    return out


def _side(misses: bool, word: str = "below") -> str:
    return word if misses else "too close to"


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
        recall_high=point.recall_high,
    )
    e.failures = judge(e, targets, margins)
    e.borderline = bool(e.failures) and not judge(e, targets, margins, hopeful=True)
    return e


def decide(estimates: list[Estimate]) -> tuple[str, Estimate | None, Estimate | None]:
    pick = cheapest(estimates)
    plain = cheapest([e for e in estimates if not e.is_index])
    if plain is None:
        # Whether an index is needed turns on the scans. If all of them clearly fail but an index
        # comes close, an index is the only hope, even though no single one can be named.
        if any(e.borderline and not e.is_index for e in estimates):
            return "too_close", pick, None
        hope = pick is not None or any(e.borderline for e in estimates)
        return ("needed" if hope else "impossible"), pick, None
    return ("not_needed_but_cheaper" if pick.is_index else "not_needed"), pick, plain


def _predict(option, samples: list[list[Point]], total, sample, settings, timing=True):
    """Full-size Points from the same option measured on growing samples."""
    rows = [points[0].rows for points in samples]
    if total == rows[-1]:
        return samples[-1]
    trials = len(sample.queries) * sample.k
    scan, ivf = option.family == "scan", option.family == "faiss_ivf"
    if scan and timing:
        row_bytes = max(1, memory_at(option, total, sample.dim, sample.kernel_metric) // total)
        timed_rows, timed, build_s, cpu_s = probe_scan(option, sample, total, row_bytes, settings)
        grow = total / timed_rows
    if timing and not scan and not ivf:
        share = None
        if option.family == "hnswlib" and sample.filter_of is not None:  # FAISS stops regardless
            allowed = np.append(sample.masks.mean(1), 1.0)  # filter -1, no filter, reads the 1.0
            share = allowed[sample.filter_of]
        near_ns, far_ns = (random_read_ns(option, n, sample, settings) for n in (rows[-1], total))
    scaled = scaled_recall(option, sample, total, settings)
    forecast = forecast_ivf(option, sample, total, settings, timing) if ivf else None
    out = []
    for i, effort in enumerate(option.efforts):
        series = [points[i] for points in samples]
        recalls, last = [p.recall for p in series], series[-1]
        high = 0.0
        if forecast:
            recall, doubt = forecast.recall[i], forecast.doubt[i]
        elif not scan:
            low, recall, high = extend_graph_recall(rows, recalls, total, trials)
            doubt = recall - low
        else:
            recall = extend_recall(rows, recalls, total, trials)
            # How far the same extrapolation overshoots a size that was measured.
            doubt = 0.0
            if len(rows) > 2:
                guess = extend_recall(rows[:-1], recalls[:-1], rows[-1], trials)
                doubt = max(0.0, guess - last.recall)
            if scaled:
                low, high = (min(recall, r) for r in scaled[i])
                recall, doubt = (low + high) / 2, max(doubt, (high - low) / 2)

        def ahead(attr, low, high, series=series):
            return power_law(rows, [getattr(p, attr) for p in series], total, low, high)

        if not timing:
            speed = (math.nan,) * 5
        elif scan:
            mean, p95, qps = timed[effort]
            speed = (mean * grow, p95 * grow, qps / grow, build_s * grow, cpu_s * grow)
        else:
            built = (ahead("build_s", 1.0, 1.5), ahead("build_cpu_s", 1.0, 1.5))
            if ivf:
                speed = (*forecast.speed[i], *built)
            else:
                mean, p95 = extend_graph_speed(rows, series, total, near_ns, far_ns, share)
                qps = last.qps * last.mean_ms / mean
                speed = (mean, p95, qps, *built)
        se = math.hypot(last.recall_se, doubt)
        best_case = max(high, recall + last.recall_se)
        out.append(Point(total, effort, recall, se, *speed, recall_high=best_case))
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


@dataclass
class Forecast:
    """Full-size predictions. They hold for any targets and cost model."""

    points: list[tuple[Option, int, Point]]  # option, memory in bytes, prediction
    skipped: list[str]
    warnings: list[str]
    context: dict

    def judge(self, targets: Targets, cost: CostModel, margins: Margins) -> Recommendation:
        margins = replace(margins, speed=max(margins.speed, self.context["timing_noise"] - 1))
        wide = replace(margins, speed=max(margins.speed, margins.predicted_graph_speed))
        guessed = ("hnswlib", "faiss_hnsw") if self.context["extrapolated"] else ()
        estimates = [
            make_estimate(
                option, point, memory, targets, cost, wide if option.family in guessed else margins
            )
            for option, memory, point in self.points
        ]
        context = {**self.context, "targets": asdict(targets), "cost_model": asdict(cost)}
        return Recommendation(
            *decide(estimates), estimates, list(self.skipped), list(self.warnings), context
        )


def forecast(
    problem: Problem,
    *,
    total_rows: int | None = None,
    sample_rows: int | None = None,
    options: list[Option] | None = None,
    settings: Settings | None = None,
    memory_limit_mb: float | None = None,
    progress: Callable[[str], None] = lambda _: None,
) -> Forecast:
    """Measure every option on samples and predict it at full size."""
    settings = settings or Settings()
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
        if memory_limit_mb is not None and mb > memory_limit_mb:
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
    points = []
    noise = [timing_noise(settings.noise_rounds)]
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
            points.append((option, memory, point))
    noise.append(timing_noise(settings.noise_rounds))
    context = {
        "rows": total,
        "measured_rows": sizes,
        "extrapolated": size < total,
        "dim": problem.dim,
        "queries": len(problem.queries),
        "k": problem.k,
        "metric": problem.metric,
        "filtered_queries": 0 if problem.filter_of is None else int((problem.filter_of >= 0).sum()),
        "timing_noise": max(noise),
        "machine": describe_machine(settings),
    }
    return Forecast(points, skipped, warnings, context)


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
    result = forecast(
        problem,
        total_rows=total_rows,
        sample_rows=sample_rows,
        options=options,
        settings=settings,
        memory_limit_mb=targets.memory_mb if prune else None,
        progress=progress,
    )
    return result.judge(targets, cost or CostModel(), margins or Margins())
