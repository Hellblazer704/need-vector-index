"""The options we compare: what each one is, how to build it, and what it will weigh."""

from __future__ import annotations

import importlib.util
import math
from dataclasses import dataclass

import numpy as np

from . import _native as nv

F32, I8 = "f32", "i8"


@dataclass(frozen=True)
class Option:
    """One buildable structure plus the search setting to sweep, cheapest first."""

    family: str
    label: str
    params: tuple[tuple[str, object], ...]
    effort_name: str
    efforts: tuple[int, ...]
    is_index: bool
    # Tie-break between options of near-equal cost: fewer moving parts first.
    complexity: int

    def __getitem__(self, key: str):
        return dict(self.params)[key]

    def name(self, effort: int) -> str:
        return f"{self.label}, {self.effort_name}={effort}" if self.effort_name else self.label


def faiss_available() -> bool:
    return importlib.util.find_spec("faiss") is not None


def _scan(label, scan, rerank, efforts, complexity):
    return Option(
        "scan",
        label,
        (("scan", scan), ("rerank", rerank)),
        "oversample" if rerank != "none" else "",
        efforts,
        False,
        complexity,
    )


def default_options(use_faiss: bool | None = None) -> list[Option]:
    """The full grid. FAISS options are added when faiss is installed."""
    if use_faiss is None:
        use_faiss = faiss_available()
    out = [
        _scan("exact float32 scan", F32, "none", (1,), 0),
        _scan("int8 scan", I8, "none", (1,), 1),
        _scan("int8 scan + float32 rerank", I8, F32, (2, 4), 2),
        _scan("binary scan + int8 rerank", "bin", I8, (4, 16, 64), 2),
        _scan("binary scan + float32 rerank", "bin", F32, (4, 16, 64), 2),
    ]
    efs = (32, 64, 128, 256, 512)
    for m in (16, 32):
        params = (("M", m), ("ef_construction", 200))
        out.append(Option("hnswlib", f"hnswlib HNSW M={m}", params, "ef", efs, True, 3))
    if use_faiss:
        params = (("M", 16), ("ef_construction", 200))
        out.append(Option("faiss_hnsw", "FAISS HNSW M=16", params, "ef", efs, True, 3))
        out.append(
            Option(
                "faiss_ivf",
                "FAISS IVF-Flat",
                (("lists_per_sqrt_n", 4),),
                "nprobe",
                (2, 8, 32, 128),
                True,
                3,
            )
        )
    return out


def ivf_lists(option: Option, n: int) -> int:
    if "lists" in dict(option.params):
        return option["lists"]
    # FAISS wants at least 39 training points per list.
    return max(1, min(int(option["lists_per_sqrt_n"] * math.sqrt(n)), n // 39))


def memory_at(option: Option, n: int, d: int, metric: str) -> int:
    """Bytes at n rows, from the data layout. No build needed, so it also prunes the search."""
    if option.family == "scan":
        used = (option["scan"], option["rerank"])
        total = 4 * n * d if F32 in used else 0
        if I8 in used:
            total += n * (d + (8 if metric == "l2" else 4))
        if "bin" in used:
            total += n * 8 * ((d + 63) // 64) + 4 * d
        return total
    if option.family == "faiss_ivf":
        return n * (4 * d + 8) + ivf_lists(option, n) * 4 * d
    m = option["M"]
    # Expected number of upper levels per row for level multiplier 1 / ln(M).
    levels = 1 / (m - 1)
    if option.family == "hnswlib":
        level0 = 4 * d + (8 * m + 4) + 8
        return int(n * (level0 + levels * (4 * m + 4) + 52))
    return int(n * (4 * d + 8 * m + levels * 4 * m + 8 + 4))


class Built:
    """A built option with one uniform search call."""

    def __init__(self, option: Option, base: np.ndarray, metric: str, threads: int):
        self.option = option
        self.base = base
        family = option.family
        if family == "scan":
            self._index = nv.ScanIndex(base, metric, option["scan"], option["rerank"])
        elif family == "hnswlib":
            self._index = nv.HnswIndex(
                base, metric, option["M"], option["ef_construction"], threads=threads
            )
        else:
            self._index = _build_faiss(option, base, metric, threads)
        self._faiss = family.startswith("faiss")
        self._filters: list = []

    def set_filters(self, masks: np.ndarray | None) -> None:
        """masks: (n_filters, rows) booleans. Preparing them is not part of query time."""
        masks = [] if masks is None else masks
        if self._faiss:
            import faiss

            self._bitmaps = [np.packbits(m, bitorder="little") for m in masks]
            self._filters = [faiss.IDSelectorBitmap(b) for b in self._bitmaps]
        else:
            self._filters = [nv.RowFilter(m) for m in masks]

    def replace_rows(self, base: np.ndarray, masks: np.ndarray | None) -> None:
        """Refill a trained IVF index with other rows, keeping its lists."""
        self._index.reset()
        self._index.add(base)
        self.base = base
        self.set_filters(masks)

    def search(self, queries, k, effort, filter_of=None, threads=1) -> np.ndarray:
        """Row ids, shape (queries, k), padded with -1."""
        if not self._faiss:
            return self._index.search(queries, k, effort, self._filters, filter_of, threads)
        import faiss

        faiss.omp_set_num_threads(threads)
        ivf = self.option.family == "faiss_ivf"

        def params(selector):
            if ivf:
                nprobe = min(effort, self._index.nlist)
                return faiss.SearchParametersIVF(nprobe=nprobe, sel=selector)
            return faiss.SearchParametersHNSW(efSearch=max(effort, k), sel=selector)

        if filter_of is None:
            return self._index.search(queries, k, params=params(None))[1]
        # FAISS takes one selector per call, so queries that share a filter go together.
        out = np.empty((len(queries), k), np.int64)
        for f in np.unique(filter_of):
            rows = np.flatnonzero(filter_of == f)
            sel = self._filters[f] if f >= 0 else None
            out[rows] = self._index.search(queries[rows], k, params=params(sel))[1]
        return out

    def count_distances(self, queries, k, effort, filter_of=None) -> np.ndarray:
        """Distance computations each query needs in an HNSW graph."""
        which = np.full(len(queries), -1) if filter_of is None else filter_of
        out = np.empty(len(queries))
        if self._faiss:
            import faiss

            for i in range(len(queries)):
                faiss.cvar.hnsw_stats.reset()
                self.search(
                    queries[i : i + 1], k, effort, None if which[i] < 0 else which[i : i + 1]
                )
                out[i] = faiss.cvar.hnsw_stats.ndis
        else:
            for i, f in enumerate(which):
                chosen = self._filters[f] if f >= 0 else None
                out[i] = self._index.count_distances(queries[i], k, effort, chosen)
        return np.maximum(out, 1)


def _build_faiss(option: Option, base: np.ndarray, metric: str, threads: int):
    import faiss

    faiss.omp_set_num_threads(threads)
    d = base.shape[1]
    kind = faiss.METRIC_INNER_PRODUCT if metric == "ip" else faiss.METRIC_L2
    if option.family == "faiss_hnsw":
        index = faiss.IndexHNSWFlat(d, option["M"], kind)
        index.hnsw.efConstruction = option["ef_construction"]
    else:
        quantizer = faiss.IndexFlat(d, kind)
        index = faiss.IndexIVFFlat(quantizer, d, ivf_lists(option, len(base)), kind)
        # Forecasts train a sample with the full-size number of lists, so few points is expected.
        index.cp.min_points_per_centroid = 1
        index.train(base)
    index.add(base)
    return index
