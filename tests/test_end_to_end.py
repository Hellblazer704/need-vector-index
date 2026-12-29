"""Whole runs on small data. Assertions avoid anything that depends on how busy the machine is."""

import json
from dataclasses import replace

import numpy as np
import pytest
from conftest import clustered

from need_vector_index import (
    CostModel,
    InputError,
    Problem,
    Settings,
    Targets,
    default_options,
    recommend,
    validate,
    validate_many,
)
from need_vector_index.cli import main
from need_vector_index.report import recommendation_text

FAST = Settings(threads=2, repeats=1, min_qps_seconds=0.01, probe_mb=16, noise_rounds=2)
# Two scans, one graph: enough to walk every path.
FEW = [o for o in default_options(False) if o.label in
       ("exact float32 scan", "binary scan + int8 rerank", "hnswlib HNSW M=16")]  # fmt: skip


@pytest.fixture(scope="module")
def problem():
    return Problem(clustered(4000, 32, 1), clustered(120, 32, 2))


def test_easy_targets_need_no_index(problem):
    r = recommend(problem, Targets(recall=0.9), options=FEW, settings=FAST)
    assert r.need_index is False
    assert not r.context["extrapolated"]
    exact = next(e for e in r.estimates if e.name == "exact float32 scan")
    assert exact.recall == 1 and exact.ok


def test_impossible_targets(problem):
    r = recommend(problem, Targets(p95_ms=1e-6), options=FEW, settings=FAST)
    assert r.verdict == "impossible" and r.pick is None and r.need_index is None
    assert all("p95" in " ".join(e.failures) for e in r.estimates)


def test_memory_target_prunes_before_building(problem):
    mb = 4000 * 32 * 2 / 1e6  # half of what float32 needs
    r = recommend(problem, Targets(recall=0.5, memory_mb=mb), options=FEW, settings=FAST)
    assert r.pick.name.startswith("binary scan + int8 rerank")
    assert len(r.skipped) == 2


def test_planning_for_more_rows_than_given(problem):
    small = recommend(problem, Targets(), options=FEW[:1], settings=FAST)
    big = recommend(problem, Targets(), total_rows=400_000, options=FEW[:1], settings=FAST)
    assert big.context["extrapolated"]
    assert big.estimates[0].memory_mb == pytest.approx(100 * small.estimates[0].memory_mb)
    assert big.estimates[0].mean_ms > 5 * small.estimates[0].mean_ms


def test_expensive_cpu_favours_the_index_and_expensive_memory_does_not():
    p = Problem(clustered(20000, 64, 1), clustered(100, 64, 2))
    t = Targets(recall=0.5)
    busy = CostModel(load_qps=1e6, rebuilds_per_day=0)
    quiet = CostModel(load_qps=1e-6, rebuilds_per_day=0)
    assert recommend(p, t, options=FEW, settings=FAST, cost=busy).pick.is_index
    assert not recommend(p, t, options=FEW, settings=FAST, cost=quiet).pick.is_index


def test_validation_runs_every_option_at_full_size(problem):
    masks = np.stack([np.arange(4000) % 3 == 0])
    which = np.where(np.arange(120) % 2, 0, -1)
    p = Problem(clustered(4000, 32, 1), problem.queries, 5, "l2", masks, which)
    v = validate(p, Targets(recall=0.8), options=FEW, settings=FAST)
    assert v.recommendation.context["measured_rows"] == [200, 400]
    assert len(v.measured) == sum(len(o.efforts) for o in FEW)
    assert v.true_best is min((e for e in v.measured if e.ok), key=lambda e: e.cost)
    assert v.regret is None or v.regret >= 0


def test_needed_without_a_pick_does_not_promise_that_an_index_fits(problem):
    r = recommend(problem, Targets(recall=0.5), options=FEW, settings=FAST)
    text = recommendation_text(replace(r, verdict="needed", pick=None))
    assert text.startswith("# No plain scan will do, and an index may not either.")
    assert "Yes, you need" not in text


def test_validating_many_targets_measures_once(problem):
    cases = [(Targets(recall=0.5), CostModel()), (Targets(p95_ms=1e-6), CostModel())]
    easy, hopeless = validate_many(problem, cases, options=FEW, settings=FAST)
    assert easy.recommendation.pick and easy.true_best
    assert hopeless.outcome == "agreed_impossible" and hopeless.verdict_correct
    assert [e.p95_ms for e in easy.measured] == [e.p95_ms for e in hopeless.measured]


def test_selective_filter_does_not_hide_a_weak_scan():
    """2% of a 1,000-row sample is about 20 rows, which oversample=4 at k=10 would cover fully."""
    base, queries = clustered(10000, 32, 1), clustered(200, 32, 2)
    masks = np.random.default_rng(3).random((1, 10000)) < 0.02
    p = Problem(base, queries, 10, "cosine", masks, np.zeros(200, int))
    v = validate(p, Targets(recall=0.95), options=[FEW[1]], settings=FAST)
    predicted, measured = v.recommendation.estimates[0], v.measured[0]
    assert measured.recall < 0.9
    assert predicted.recall < 0.95


def test_bad_sizes(problem):
    for kw in (dict(total_rows=10), dict(sample_rows=9999), dict(sample_rows=50)):
        with pytest.raises(InputError):
            recommend(problem, Targets(), options=FEW, settings=FAST, **kw)


def test_cli(tmp_path, capsys):
    base, queries = tmp_path / "b.npy", tmp_path / "q.npy"
    np.save(base, clustered(1500, 24, 1))
    np.save(queries, clustered(30, 24, 2))
    (tmp_path / "m.csv").write_text("lang\n" + "en\nde\n" * 750)
    (tmp_path / "f.jsonl").write_text('{"lang": "en"}\n{}\n' * 15)
    args = ["check", str(base), str(queries), "--recall", "0.8", "--quiet", "--threads", "2",
            "--metadata", str(tmp_path / "m.csv"), "--filters", str(tmp_path / "f.jsonl"),
            "--report", str(tmp_path / "r.md"), "--json", str(tmp_path / "r.json")]  # fmt: skip
    assert main(args) == 0
    text = capsys.readouterr().out
    assert "you do not need a vector index" in text
    assert "15 filtered" in text and "Only 30 queries" in text
    assert (tmp_path / "r.md").read_text(encoding="utf-8") in text
    assert json.loads((tmp_path / "r.json").read_text())["need_index"] is False
    assert main([*args[:3], "--p95-ms", "0.000001", "--quiet", "--no-faiss"]) == 1
    assert main(["info"]) == 0


def test_cli_errors_are_one_line(tmp_path, capsys):
    np.save(tmp_path / "b.npy", np.ones((20, 4)))
    good = str(tmp_path / "b.npy")
    for args in (
        ["check", "nope.npy", good],
        ["check", good, good, "--recall", "2"],
        ["check", good, good, "--filters", "x.jsonl"],
        ["check", good, good, "--k", "50"],
        ["validate", good, good, "--fraction", "3"],
        ["check", good, good, "--threads", "0"],
    ):
        assert main(args) == 2
        err = capsys.readouterr().err
        assert err.startswith("error: ") and err.count("\n") == 1
