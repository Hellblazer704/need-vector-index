"""The user's data and targets, validated once so later code can trust them."""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np


class InputError(ValueError):
    """The data or the targets cannot be used as given."""


@dataclass(frozen=True)
class Targets:
    recall: float = 0.95
    p95_ms: float | None = None
    qps: float | None = None
    memory_mb: float | None = None

    def __post_init__(self):
        if not 0 < self.recall <= 1:
            raise InputError(f"recall target must be in (0, 1], got {self.recall}")
        for name in ("p95_ms", "qps", "memory_mb"):
            value = getattr(self, name)
            if value is not None and not (np.isfinite(value) and value > 0):
                raise InputError(f"{name} target must be a positive number, got {value}")


@dataclass(frozen=True)
class CostModel:
    """Relative running cost: CPU cores kept busy, plus memory held.

    One core is worth `gb_per_core` GB of memory. The default of 8 is an assumption, not a price
    quote: set it from your own provider's prices.
    """

    gb_per_core: float = 8.0
    rebuilds_per_day: float = 1.0
    load_qps: float | None = None  # defaults to the qps target, else 1

    def __post_init__(self):
        if not self.gb_per_core > 0:
            raise InputError("gb_per_core must be positive")
        if not self.rebuilds_per_day >= 0:
            raise InputError("rebuilds_per_day must not be negative")
        if self.load_qps is not None and not self.load_qps > 0:
            raise InputError("load_qps must be positive")

    def cost(self, mean_ms: float, build_cpu_s: float, memory: float, targets: Targets) -> float:
        load = self.load_qps or targets.qps or 1.0
        cores = load * mean_ms / 1000 + self.rebuilds_per_day * build_cpu_s / 86400
        return cores + memory / 1e9 / self.gb_per_core


@dataclass
class Problem:
    base: np.ndarray
    queries: np.ndarray
    k: int = 10
    metric: str = "cosine"
    masks: np.ndarray | None = None  # (n_filters, rows) bool
    filter_of: np.ndarray | None = None  # per query: row of `masks`, or -1 for no filter
    kernel_metric: str = field(init=False)

    def __post_init__(self):
        if self.metric not in ("cosine", "ip", "l2"):
            raise InputError(f"metric must be cosine, ip or l2, got {self.metric!r}")
        self.base = _matrix(self.base, "embeddings")
        self.queries = _matrix(self.queries, "queries")
        n, d = self.base.shape
        if self.queries.shape[1] != d:
            raise InputError(
                f"queries have {self.queries.shape[1]} dimensions but embeddings have {d}"
            )
        if not 1 <= self.k <= n:
            raise InputError(
                f"k must be between 1 and the number of embeddings ({n}), got {self.k}"
            )
        self.kernel_metric = "l2" if self.metric == "l2" else "ip"
        if self.metric == "cosine":
            self.base = _normalised(self.base, "embeddings")
            self.queries = _normalised(self.queries, "queries")
        if (self.masks is None) != (self.filter_of is None):
            raise InputError("masks and filter_of must be given together")
        if self.masks is not None:
            self.masks = np.asarray(self.masks)
            if self.masks.dtype != bool or self.masks.ndim != 2 or self.masks.shape[1] != n:
                raise InputError(f"masks must be a boolean array of shape (filters, {n})")
            which = np.asarray(self.filter_of)
            if which.shape != (len(self.queries),) or which.dtype.kind not in "iu":
                raise InputError("filter_of must hold one integer per query")
            if which.min() < -1 or which.max() >= len(self.masks):
                raise InputError("filter_of refers to a filter that does not exist")
            self.filter_of = which.astype(np.int64)

    @property
    def rows(self) -> int:
        return len(self.base)

    @property
    def dim(self) -> int:
        return self.base.shape[1]

    def subset(self, rows: np.ndarray) -> Problem:
        """The same queries over some of the rows. Skips re-validation."""
        out = object.__new__(Problem)
        out.__dict__.update(self.__dict__)
        out.base = np.ascontiguousarray(self.base[rows])
        out.masks = None if self.masks is None else self.masks[:, rows]
        return out

    def with_k(self, k: int) -> Problem:
        out = object.__new__(Problem)
        out.__dict__.update(self.__dict__)
        out.k = k
        return out


def _matrix(a, what: str) -> np.ndarray:
    a = np.asarray(a)
    if a.ndim != 2 or 0 in a.shape:
        raise InputError(f"{what} must be a non-empty 2-D array, got shape {a.shape}")
    if a.dtype.kind not in "fiu":
        raise InputError(f"{what} must be numeric, got dtype {a.dtype}")
    if a.shape[1] > 65536:
        raise InputError(f"{what} have {a.shape[1]} dimensions; at most 65536 are supported")
    a = np.ascontiguousarray(a, dtype=np.float32)
    # Check in chunks: a whole-array isfinite would allocate a byte per value.
    for i in range(0, len(a), 65536):
        bad = ~np.isfinite(a[i : i + 65536]).all(axis=1)
        if bad.any():
            raise InputError(f"{what} contain NaN or infinity, first at row {i + bad.argmax()}")
    return a


def _normalised(a: np.ndarray, what: str) -> np.ndarray:
    norms = np.linalg.norm(a, axis=1, keepdims=True)
    if (norms == 0).any():
        raise InputError(
            f"{what} row {int((norms == 0).argmax())} is all zeros, so cosine is undefined"
        )
    return a / norms
