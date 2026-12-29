"""Check a sample-based pick against every option run at full size."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .measure import Settings, ground_truth, measure_option
from .options import default_options, memory_at
from .problem import CostModel, Problem, Targets
from .recommend import (
    NO_MARGINS,
    Estimate,
    Forecast,
    Margins,
    Recommendation,
    cheapest,
    decide,
    forecast,
    make_estimate,
)


@dataclass
class Validation:
    # best | costlier | pick_misses_targets | missed_a_fit | undecided | agreed_impossible
    outcome: str
    verdict_correct: bool | None  # None when the recommendation was "too close to call"
    regret: float | None  # extra cost of the pick over the true best, as a fraction
    pick_at_full_size: Estimate | None
    true_best: Estimate | None
    true_verdict: str
    recommendation: Recommendation
    measured: list[Estimate]

    def as_dict(self) -> dict:
        return {**asdict(self), "recommendation": self.recommendation.as_dict()}


def validate(
    problem: Problem,
    targets: Targets,
    *,
    fraction: float = 0.1,
    cost: CostModel | None = None,
    options=None,
    settings: Settings | None = None,
    progress=lambda _: None,
) -> Validation:
    """Recommend from a sample, then measure every option on all rows and compare."""
    return validate_many(
        problem,
        [(targets, cost or CostModel())],
        fraction=fraction,
        options=options,
        settings=settings,
        progress=progress,
    )[0]


def validate_many(
    problem: Problem,
    cases: list[tuple[Targets, CostModel]],
    *,
    fraction: float = 0.1,
    options=None,
    settings: Settings | None = None,
    progress=lambda _: None,
) -> list[Validation]:
    """Like validate, for several targets at once: the data is measured only one time."""
    settings = settings or Settings()
    options = default_options() if options is None else options
    predicted = forecast(
        problem,
        sample_rows=int(problem.rows * fraction),
        options=options,
        settings=settings,
        progress=lambda s: progress(f"sample: {s}"),
    )
    truth = ground_truth(problem, settings.threads)
    actual = []
    for option in options:
        progress(f"full size: {option.label}")
        memory = memory_at(option, problem.rows, problem.dim, problem.kernel_metric)
        for point in measure_option(option, problem, truth, settings):
            actual.append((option, memory, point))
    return [_compare(predicted, actual, targets, cost) for targets, cost in cases]


def _compare(predicted: Forecast, actual, targets: Targets, cost: CostModel) -> Validation:
    rec = predicted.judge(targets, cost, Margins())
    measured = [
        make_estimate(option, point, memory, targets, cost, NO_MARGINS)
        for option, memory, point in actual
    ]
    true_verdict, _, _ = decide(measured)
    # The true best is the plain minimum: the recommender's preference for simplicity counts as
    # regret here instead of being hidden.
    best = cheapest(measured, tie=0.0)
    pick = None
    if rec.pick is not None:
        pick = next(e for e in measured if e.name == rec.pick.name)
    regret = None
    if pick is None:
        if rec.verdict == "too_close":
            outcome = "undecided"
        else:
            outcome = "agreed_impossible" if best is None else "missed_a_fit"
    elif not pick.ok:
        outcome = "pick_misses_targets"
    else:
        regret = pick.cost / best.cost - 1
        outcome = "best" if pick is best else "costlier"
    need = {"needed": True, "impossible": None}
    correct = need.get(rec.verdict, False) == need.get(true_verdict, False)
    if rec.verdict == "too_close":
        correct = None
    return Validation(outcome, correct, regret, pick, best, true_verdict, rec, measured)
