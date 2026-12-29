"""The SIMD kernels must agree with scalar code, and the scans with plain NumPy."""

import numpy as np
import pytest

from need_vector_index import _native as nv

SIMD = [isa for isa in nv.supported_isas() if isa != "scalar"]
# Every length around a vector-register boundary, so all tail paths run.
DIMS = [*range(1, 70), 95, 96, 97, 127, 128, 129, 255, 384, 767, 768, 1536]


def exact(base, q, k, metric, mask=None):
    b, x = base.astype(np.float64), q.astype(np.float64)
    dist = -(b @ x) if metric == "ip" else ((b - x) ** 2).sum(1)
    if mask is not None:
        dist = np.where(mask, dist, np.inf)
    order = np.argsort(dist, kind="stable")[:k]
    return order[np.isfinite(dist[order])]


@pytest.mark.parametrize("isa", SIMD)
@pytest.mark.parametrize("op", ["dot", "l2"])
def test_f32_kernels_match_scalar(isa, op):
    rng = np.random.default_rng(0)
    for d in DIMS:
        q, base = rng.normal(size=d).astype("f4"), rng.normal(size=(5, d)).astype("f4")
        got, want = nv.kernel_f32(op, q, base, isa), nv.kernel_f32(op, q, base, "scalar")
        # The sums are ordered differently, so allow rounding error relative to the term sizes.
        scale = np.abs(q * base).sum(1) + 1 if op == "dot" else want + 1
        assert np.all(np.abs(got - want) <= 1e-5 * scale), d


@pytest.mark.parametrize("isa", SIMD)
def test_i8_kernel_is_exactly_scalar(isa):
    rng = np.random.default_rng(0)
    for d in DIMS:
        q = rng.integers(-127, 128, size=d).astype("i1")
        base = rng.integers(-127, 128, size=(5, d)).astype("i1")
        base[0], base[1] = 127, -127
        np.testing.assert_array_equal(
            nv.kernel_dot_i8(q, base, isa), nv.kernel_dot_i8(q, base, "scalar")
        )


@pytest.mark.parametrize("isa", nv.supported_isas())
def test_i8_extremes_do_not_overflow(isa):
    d = 65536
    q, base = np.full(d, -127, "i1"), np.array([[127], [-127]], "i1").repeat(d, 1)
    assert nv.kernel_dot_i8(q, base, isa).tolist() == [-127 * 127 * d, 127 * 127 * d]


@pytest.mark.parametrize("isa", nv.supported_isas())
def test_hamming_kernel(isa):
    rng = np.random.default_rng(0)
    for words in range(1, 34):
        q = rng.integers(0, 2**64, size=words, dtype="u8")
        base = rng.integers(0, 2**64, size=(5, words), dtype="u8")
        base[0], base[1] = q, ~q
        want = np.unpackbits((q ^ base).view("u1"), axis=1).sum(1)
        np.testing.assert_array_equal(nv.kernel_hamming(q, base, isa), want)


@pytest.mark.parametrize("isa", nv.supported_isas())
@pytest.mark.parametrize("metric", ["ip", "l2"])
def test_float_scan_matches_numpy(data, isa, metric):
    base, queries = data
    got = nv.ScanIndex(base, metric, "f32", isa=isa).search(queries, 10, threads=3)
    for row, q in zip(got, queries, strict=True):
        np.testing.assert_array_equal(row, exact(base, q, 10, metric))


@pytest.mark.parametrize("metric", ["ip", "l2"])
@pytest.mark.parametrize("scan", ["i8", "bin"])
def test_full_rerank_is_exact(data, metric, scan):
    base, queries = data
    index = nv.ScanIndex(base, metric, scan, "f32")
    got = index.search(queries, 10, effort=len(base) // 10)
    for row, q in zip(got, queries, strict=True):
        np.testing.assert_array_equal(row, exact(base, q, 10, metric))


@pytest.mark.parametrize("metric", ["ip", "l2"])
def test_quantised_scans_do_not_depend_on_isa(data, metric):
    base, queries = data
    for scan, rerank in [("i8", "none"), ("bin", "i8")]:
        runs = [
            nv.ScanIndex(base, metric, scan, rerank, isa=isa).search(queries, 10, effort=8)
            for isa in nv.supported_isas()
        ]
        for run in runs[1:]:
            np.testing.assert_array_equal(run, runs[0])


@pytest.mark.parametrize("metric", ["ip", "l2"])
def test_int8_scan_recall(data, metric):
    base, queries = data
    got = nv.ScanIndex(base, metric, "i8").search(queries, 10)
    hits = [
        len(set(r) & set(exact(base, q, 10, metric))) for r, q in zip(got, queries, strict=True)
    ]
    assert np.mean(hits) / 10 > 0.95


def make_index(base, kind):
    if kind == "hnsw":
        return nv.HnswIndex(base, "l2", M=16, ef_construction=100)
    return nv.ScanIndex(base, "l2", kind, "none" if kind == "f32" else "f32")


@pytest.mark.parametrize("kind", ["f32", "i8", "bin", "hnsw"])
def test_filters(data, kind):
    base, queries = data
    rng = np.random.default_rng(3)
    masks = [rng.random(len(base)) < 0.3, np.arange(len(base)) < 4, np.zeros(len(base), bool)]
    filters = [nv.RowFilter(m) for m in masks]
    assert [f.count for f in filters][1:] == [4, 0]
    which = np.arange(len(queries)) % 4 - 1
    got = make_index(base, kind).search(queries, 10, 300, filters, which)
    for row, f in zip(got, which, strict=True):
        found = row[row >= 0]
        assert len(set(found)) == len(found)
        if f >= 0:
            assert masks[f][found].all()
            assert len(found) <= masks[f].sum()
        else:
            assert len(found) == 10
    if kind == "f32":
        assert all(sorted(r[r >= 0]) == [0, 1, 2, 3] for r in got[which == 1])


@pytest.mark.parametrize("metric", ["ip", "l2"])
def test_hnsw_recall_and_threads(data, metric):
    base, queries = data
    index = nv.HnswIndex(base, metric, M=16, ef_construction=200, threads=2)
    one, many = index.search(queries, 10, 200), index.search(queries, 10, 200, threads=4)
    np.testing.assert_array_equal(one, many)
    hits = [
        len(set(r) & set(exact(base, q, 10, metric))) for r, q in zip(one, queries, strict=True)
    ]
    assert np.mean(hits) / 10 > 0.9


def test_memory_accounting(data):
    base, _ = data
    n, d = base.shape
    assert nv.ScanIndex(base, "ip", "f32").memory_bytes == 4 * n * d
    assert nv.ScanIndex(base, "ip", "i8").memory_bytes == n * (d + 4)
    assert nv.ScanIndex(base, "l2", "i8").memory_bytes == n * (d + 8)
    assert nv.ScanIndex(base, "ip", "bin", "f32").memory_bytes == n * (4 * d + 8) + 4 * d
    assert nv.HnswIndex(base, "l2").memory_bytes > 4 * n * d


def test_scan_keeps_base_alive():
    index = nv.ScanIndex(np.eye(200, dtype="f4"), "ip", "f32")
    junk = [np.full((200, 200), 7, "f4") for _ in range(20)]
    assert index.search(np.eye(200, dtype="f4")[:3], 1)[:, 0].tolist() == [0, 1, 2]
    assert junk


def test_bad_arguments(data):
    base, queries = data
    index = nv.ScanIndex(base, "ip", "f32")
    with pytest.raises(ValueError, match="dimension"):
        index.search(queries[:, :5].copy(), 3)
    with pytest.raises(ValueError, match="k must"):
        index.search(queries, 0)
    with pytest.raises(ValueError, match="filter length"):
        index.search(queries, 3, 1, [nv.RowFilter(np.ones(7, bool))], np.zeros(len(queries), "i8"))
    with pytest.raises(ValueError, match="does not exist"):
        index.search(queries, 3, 1, [], np.zeros(len(queries), "i8"))
    with pytest.raises(ValueError, match="instruction set"):
        nv.ScanIndex(base, "ip", "f32", isa="mmx")
    with pytest.raises(ValueError, match="empty"):
        nv.ScanIndex(np.zeros((0, 4), "f4"), "ip", "f32")
