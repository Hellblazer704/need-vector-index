"""Decisions, predictions, filters and input checks. No timing involved."""

import json

import numpy as np
import pytest
from conftest import clustered

import need_vector_index as nvi
from need_vector_index.data import filter_mask
from need_vector_index.measure import Point, Truth, ground_truth, measure_option, recall_per_query
from need_vector_index.options import Built, default_options, memory_at
from need_vector_index.problem import CostModel, InputError, Problem, Targets
from need_vector_index.recommend import (
    NO_MARGINS,
    Estimate,
    Margins,
    Recommendation,
    cheapest,
    decide,
    extend_graph_recall,
    extend_graph_speed,
    extend_recall,
    forecast_ivf,
    judge,
    power_law,
    sample_sizes,
)


def est(name="x", index=False, cost=1.0, complexity=0, failures=(), **kw):
    fields = dict(
        recall=1.0, recall_se=0.0, mean_ms=1.0, p95_ms=1.0, qps=100.0,
        build_s=0.0, build_cpu_s=0.0, memory_mb=10.0,
    ) | kw  # fmt: skip
    fields.setdefault("recall_high", fields["recall"])
    return Estimate(
        name=name, family="f", is_index=index, complexity=complexity, effort=1, cost=cost,
        failures=list(failures), **fields,
    )  # fmt: skip


@pytest.mark.parametrize(
    "options, verdict, pick",
    [
        ([est("scan"), est("graph", True, 2.0)], "not_needed", "scan"),
        ([est("scan", cost=5), est("graph", True, 2.0)], "not_needed_but_cheaper", "graph"),
        ([est("scan", failures=["slow"]), est("graph", True)], "needed", "graph"),
        ([est("scan", failures=["slow"])], "impossible", None),
        ([], "impossible", None),
    ],
)
def test_verdicts(options, verdict, pick):
    got, chosen, _ = decide(options)
    assert got == verdict
    assert (chosen.name if chosen else None) == pick


def test_near_ties_go_to_the_simpler_option():
    options = [est("graph", True, 1.0, 3), est("scan", False, 1.04, 0)]
    assert cheapest(options).name == "scan"
    assert cheapest(options, tie=0.0).name == "graph"


def test_judge_applies_margins():
    t = Targets(recall=0.95, p95_ms=10, qps=100, memory_mb=10)
    edge = est(recall=0.955, recall_se=0.01, p95_ms=9.5, qps=105)
    assert judge(edge, t, NO_MARGINS) == []
    assert len(judge(edge, t, Margins())) == 3
    assert len(judge(est(recall=0.5, p95_ms=11, qps=50, memory_mb=11), t, NO_MARGINS)) == 4


def test_cost_counts_load_rebuilds_and_memory():
    c = CostModel(gb_per_core=4, rebuilds_per_day=2, load_qps=100)
    assert c.cost(5.0, 43200, 8e9, Targets()) == pytest.approx(0.5 + 1.0 + 2.0)
    assert CostModel(rebuilds_per_day=0).cost(1000, 1, 0, Targets(qps=3)) == pytest.approx(3)


def test_too_close_to_call():
    near = est("scan", failures=["p95"], borderline=True)
    graph = est("graph", True)
    assert decide([near, graph])[0] == "too_close"
    assert decide([near, graph])[1] is graph  # still offers the option that clearly passes
    assert decide([near])[:2] == ("too_close", None)
    # A clear scan settles it, and a borderline index does not matter once another one passes.
    assert decide([near, est("other scan"), graph])[0] == "not_needed"
    far = est("scan", failures=["p95"])
    assert decide([far, graph, est("g2", True, failures=["p95"], borderline=True)])[0] == "needed"
    # Every scan clearly fails, so an index is needed even if no single one clearly passes.
    unsure = est("g2", True, failures=["p95"], borderline=True)
    assert decide([far, unsure])[:2] == ("needed", None)
    assert decide([far, est("g3", True, failures=["p95"])])[0] == "impossible"


def test_hopeful_judging_uses_the_error_the_other_way():
    t, m = Targets(recall=0.9, p95_ms=1), Margins(speed=0.3)
    # The published case: predicted 1.21 ms, measured 0.80 ms, target 1 ms.
    assert judge(est(p95_ms=1.21), t, m) and not judge(est(p95_ms=1.21), t, m, hopeful=True)
    assert judge(est(p95_ms=1.4), t, m, hopeful=True)
    low = est(recall=0.85, recall_high=0.92)
    assert judge(low, t, m) and not judge(low, t, m, hopeful=True)


def test_graph_recall_range():
    rows = [2000, 4000, 8000]
    low, mid, high = extend_graph_recall(rows, [0.99, 0.96, 0.93], 80000, 4000)
    assert low < mid < high == 0.93
    assert extend_graph_recall(rows, [1, 1, 1], 80000, 4000)[1] > 0.999
    assert extend_graph_recall(rows, [0.9, 0.91, 0.92], 80000, 4000)[1] == pytest.approx(
        0.92, abs=1e-3
    )


def _graph(rows, counts, ms=0.1):
    return Point(rows, 64, 0.9, 0.01, ms, 2 * ms, 1.0, 1.0, 1.0, np.asarray(counts, float))


def test_graph_speed_is_count_times_cost():
    rows, total = [5_000, 10_000], 100_000
    flat = [_graph(5_000, [1000] * 20), _graph(10_000, [1000] * 20)]
    assert extend_graph_speed(rows, flat, total, 20, 20) == pytest.approx((0.1, 0.2))
    # Each distance costs 100 ns here, 40 of them more once the graph leaves the cache.
    assert extend_graph_speed(rows, flat, total, 20, 60)[0] == pytest.approx(0.14)
    # The count grew by sqrt(2) per doubling, and is extended at half that rate.
    grew = [_graph(5_000, [1000] * 20), _graph(10_000, [1000 * 2**0.5] * 20)]
    assert extend_graph_speed(rows, grew, total, 20, 20)[0] == pytest.approx(0.1 * 10**0.25)


def test_graph_speed_follows_selective_filters():
    rows, total = [5_000, 10_000], 100_000
    # One query in ten has a filter so selective that it walked nearly the whole sample.
    share = np.array([1.0] * 18 + [0.001] * 2)
    series = [_graph(5_000, [1000] * 18 + [4_900] * 2), _graph(10_000, [1000] * 18 + [9_800] * 2)]
    plain = extend_graph_speed(rows, series, total, 20, 20)[1]
    filtered = extend_graph_speed(rows, series, total, 20, 20, share)[1]
    assert filtered == pytest.approx(10 * plain, rel=0.1)
    # With a wider filter the walk ends once enough rows are found, long before all are visited.
    share[-2:] = 0.05
    assert extend_graph_speed(rows, series, total, 20, 20, share)[1] < 3 * plain


def test_distances_are_counted(data):
    base, queries = data
    problem = Problem(base, queries, 10, "l2")
    for option in default_options():
        if "HNSW" not in option.label:
            continue
        built = Built(option, problem.base, problem.kernel_metric, 1)
        few, many = (built.count_distances(problem.queries, 10, ef) for ef in (16, 256))
        assert (few >= 10).all() and (many <= 2 * len(base)).all() and many.mean() > few.mean()


def test_near_misses_are_reported_only_when_cheaper():
    pick = est("pick", cost=2.0)
    near = est("near", cost=1.0, failures=["recall"], borderline=True)
    dear = est("dear", cost=3.0, failures=["recall"], borderline=True)
    r = Recommendation("not_needed", pick, pick, [pick, near, dear], [], [], {})
    assert [e.name for e in r.near_misses] == ["near"]


def test_power_law_extends_and_clamps():
    rows = [100, 200, 400]
    assert power_law(rows, [1, 2, 4], 4000, 0, 1) == pytest.approx(40)
    assert power_law(rows, [1, 4, 16], 4000, 0, 1) == pytest.approx(160)
    assert power_law(rows, [4, 2, 1], 4000, 0, 1) == pytest.approx(1)


def test_recall_falls_or_holds_but_never_rises():
    rows = [1000, 2000, 4000]
    assert extend_recall(rows, [0.99, 0.98, 0.96], 40000, 10000) < 0.9
    assert extend_recall(rows, [0.90, 0.92, 0.94], 40000, 10000) == pytest.approx(0.94, abs=1e-3)
    # No misses seen, or a single one, must not be blown up into a large predicted loss.
    assert extend_recall(rows, [1, 1, 1], 40000, 2000) > 0.999
    assert extend_recall(rows, [1, 1, 0.9995], 40000, 2000) > 0.99
    assert extend_recall(rows, [1, 1, 0.99], 4000, 10000) == 0.99


def test_sample_sizes():
    assert sample_sizes(500, 500) == [500]
    assert sample_sizes(8000, 80000) == [2000, 4000, 8000]
    assert sample_sizes(400, 9000) == [200, 400]


@pytest.mark.parametrize("option", default_options(), ids=lambda o: o.label)
@pytest.mark.parametrize("metric", ["ip", "l2"])
def test_memory_formula_matches_built_structure(data, option, metric):
    base, _ = data
    built = Built(option, base, metric, 1)
    want = memory_at(option, *base.shape, metric)
    if option.family in ("scan", "hnswlib"):
        real = built._index.memory_bytes
    else:
        import faiss

        real = faiss.serialize_index(built._index).nbytes
    assert real == pytest.approx(want, rel=0.0 if option.family == "scan" else 0.02)


@pytest.mark.parametrize("option", default_options(), ids=lambda o: o.label)
def test_every_option_respects_filters_and_finds_neighbours(data, option):
    base, queries = data
    masks = np.stack([np.arange(len(base)) % 2 == 0, np.arange(len(base)) % 5 == 0])
    which = np.arange(len(queries)) % 3 - 1
    p = Problem(base, queries, 10, "cosine", masks, which)
    truth = ground_truth(p, 2)
    built = Built(option, p.base, p.kernel_metric, 1)
    built.set_filters(p.masks)
    ids = built.search(p.queries, 10, option.efforts[-1], p.filter_of, 2)
    for row, f in zip(ids, which, strict=True):
        assert f < 0 or masks[f][row[row >= 0]].all()
    assert recall_per_query(p, truth, ids).mean() > 0.9


def test_recall_counts_ties_and_skips_empty_filters():
    base = np.array([[1, 0], [1, 0], [0, 1]], "f4")
    masks = np.array([[False] * 3])
    p = Problem(base, base[:2], 1, "ip", masks, np.array([-1, 0]))
    truth = ground_truth(p, 1)
    assert truth.count.tolist() == [1, 0]
    # Row 1 is a duplicate of row 0, so returning it is just as right.
    assert recall_per_query(p, truth, np.array([[1], [-1]])).tolist() == [1.0]
    assert recall_per_query(p, truth, np.array([[2], [-1]])).tolist() == [0.0]
    assert isinstance(truth, Truth)


def test_ivf_forecast_uses_the_full_size_number_of_lists():
    """The published miss: nprobe=2 covers far more of a small sample's few lists."""
    pytest.importorskip("faiss")
    option = next(o for o in default_options() if o.family == "faiss_ivf")
    base, queries = clustered(20000, 24, 5, 150, 0.6), clustered(200, 24, 6, 150, 0.6)
    full = Problem(base, queries, 10)
    settings = nvi.Settings(threads=2)
    measured = measure_option(option, full, ground_truth(full, 2), settings, timing=False)[0]
    sample = full.subset(np.arange(2000))
    naive = measure_option(option, sample, ground_truth(sample, 2), settings, timing=False)[0]
    forecast = forecast_ivf(option, sample, 20000, settings, timing=False)
    assert naive.recall - measured.recall > 0.05  # the trap is real on this data
    assert abs(forecast.recall[0] - measured.recall) < naive.recall - measured.recall
    assert not forecast.speed


def test_filter_language():
    cols = {"lang": np.array(["en", "de", "en"]), "year": np.array([2019.0, 2021, 2022])}
    check = lambda spec: filter_mask(cols, spec, 3).tolist()  # noqa: E731
    assert check({"lang": "en"}) == [True, False, True]
    assert check({"lang": ["de", "fr"]}) == [False, True, False]
    assert check({"lang": "en", "year": {">=": 2020, "<": 2023}}) == [False, False, True]
    assert check({"year": {"in": [2019, 2022]}}) == [True, False, True]
    for bad in ({"nope": 1}, {"lang": 3}, {"year": "x"}, {"year": {"~": 1}}):
        with pytest.raises(InputError):
            check(bad)


def test_filter_files(tmp_path):
    (tmp_path / "m.csv").write_text("lang,year\nen,2019\nde,2021\nen,2022\n")
    (tmp_path / "f.jsonl").write_text('{"lang": "en"}\n{}\nnull\n{"lang": "en"}\n')
    cols = nvi.load_metadata(tmp_path / "m.csv")
    masks, which = nvi.build_filters(cols, nvi.load_filters(tmp_path / "f.jsonl"), 3, 4)
    assert masks.tolist() == [[True, False, True]]
    assert which.tolist() == [0, -1, -1, 0]
    with pytest.raises(InputError, match="filters for"):
        nvi.build_filters(cols, [{}], 3, 4)
    with pytest.raises(InputError, match="values for"):
        nvi.build_filters(cols, [{}], 5, 1)
    (tmp_path / "bad.jsonl").write_text("{}\n{oops\n")
    with pytest.raises(InputError, match="line 2"):
        nvi.load_filters(tmp_path / "bad.jsonl")
    (tmp_path / "bad.csv").write_text("a,b\n1\n")
    with pytest.raises(InputError, match="line 2"):
        nvi.load_metadata(tmp_path / "bad.csv")


def test_vector_files(tmp_path):
    a = np.arange(12, dtype="f4").reshape(3, 4)
    np.save(tmp_path / "a.npy", a)
    np.testing.assert_array_equal(nvi.load_vectors(tmp_path / "a.npy"), a)
    rows = np.hstack([np.full((3, 1), 4, "i4"), a.view("i4")])
    rows.tofile(tmp_path / "a.fvecs")
    np.testing.assert_array_equal(nvi.load_vectors(tmp_path / "a.fvecs"), a)
    (tmp_path / "b.npy").write_bytes(b"junk")
    np.array([4, 1, 2], "i4").tofile(tmp_path / "c.fvecs")
    np.save(tmp_path / "obj.npy", np.array([{}], dtype=object))
    for name in ("b.npy", "c.fvecs", "obj.npy", "missing.npy", "x.txt"):
        with pytest.raises(InputError):
            nvi.load_vectors(tmp_path / name)


@pytest.mark.parametrize(
    "kwargs, message",
    [
        (dict(base=np.zeros(3)), "2-D"),
        (dict(base=np.zeros((0, 4))), "non-empty"),
        (dict(base=np.array([["a"]])), "numeric"),
        (dict(base=np.array([[1.0, np.nan]])), "NaN"),
        (dict(queries=np.ones((2, 3))), "dimensions"),
        (dict(base=np.zeros((5, 2))), "all zeros"),
        (dict(k=0), "k must"),
        (dict(k=99), "k must"),
        (dict(metric="manhattan"), "metric"),
        (dict(masks=np.ones((1, 5), bool)), "together"),
        (dict(masks=np.ones((1, 4), bool), filter_of=[0, 0]), "masks"),
        (dict(masks=np.ones((1, 5), bool), filter_of=[0, 1]), "does not exist"),
        (dict(masks=np.ones((1, 5), bool), filter_of=[0.5, 0]), "integer"),
    ],
)
def test_problem_rejects_bad_input(kwargs, message):
    good = dict(base=np.ones((5, 2)), queries=np.ones((2, 2)), k=1)
    with pytest.raises(InputError, match=message):
        Problem(**(good | kwargs))


@pytest.mark.parametrize("kw", [dict(recall=0), dict(recall=1.1), dict(p95_ms=0), dict(qps=-1)])
def test_targets_reject_nonsense(kw):
    with pytest.raises(InputError):
        Targets(**kw)


def test_cosine_does_not_change_the_callers_array():
    base = np.full((5, 2), 3, "f4")
    Problem(base, base[:1], 1, "cosine")
    assert (base == 3).all()


def test_json_is_serialisable():
    r = nvi.Recommendation("needed", est(), None, [est()], [], [], {})
    assert json.loads(json.dumps(r.as_dict()))["need_index"] is True
