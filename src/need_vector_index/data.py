"""Load vectors, metadata and per-query filters from files."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from .problem import InputError

_OPS = {
    "=": np.equal,
    "!=": np.not_equal,
    "<": np.less,
    "<=": np.less_equal,
    ">": np.greater,
    ">=": np.greater_equal,
}


def _existing(path, what: str) -> Path:
    path = Path(path)
    if not path.is_file():
        raise InputError(f"{what} file not found: {path}")
    return path


def load_vectors(path, what: str = "vectors") -> np.ndarray:
    """A 2-D .npy array, or a .fvecs file. .npy files are memory-mapped."""
    path = _existing(path, what)
    try:
        if path.suffix == ".npy":
            return np.load(path, mmap_mode="r", allow_pickle=False)
        if path.suffix == ".fvecs":
            raw = np.fromfile(path, dtype="<i4")
            d = int(raw[0]) if len(raw) else 0
            if d <= 0 or len(raw) % (d + 1) or (raw[:: d + 1] != d).any():
                raise InputError(f"{path} is not a valid .fvecs file")
            return raw.reshape(-1, d + 1)[:, 1:].view("<f4")
    except (ValueError, OSError, EOFError) as e:
        raise InputError(f"could not read {path}: {e}") from e
    raise InputError(f"{what} must be a .npy or .fvecs file, got {path.name}")


def load_metadata(path) -> dict[str, np.ndarray]:
    """Columns from a .csv file with a header, or an .npz file with one array per column."""
    path = _existing(path, "metadata")
    if path.suffix == ".npz":
        try:
            with np.load(path, allow_pickle=False) as z:
                return {name: z[name] for name in z.files}
        except (ValueError, OSError) as e:
            raise InputError(f"could not read {path}: {e}") from e
    if path.suffix != ".csv":
        raise InputError(f"metadata must be a .csv or .npz file, got {path.name}")
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if not header:
            raise InputError(f"{path} is empty")
        rows = list(reader)
    for i, row in enumerate(rows):
        if len(row) != len(header):
            raise InputError(f"{path} line {i + 2} has {len(row)} fields, expected {len(header)}")
    return {name: _column([r[i] for r in rows]) for i, name in enumerate(header)}


def _column(values: list[str]) -> np.ndarray:
    try:
        return np.array(values, dtype=np.float64)
    except ValueError:
        return np.array(values, dtype=np.str_)


def load_filters(path) -> list[dict]:
    """One JSON object per line, one line per query. {} or null means no filter."""
    out = []
    lines = _existing(path, "filters").read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as e:
            raise InputError(f"{path} line {i} is not valid JSON: {e.msg}") from e
        if value is not None and not isinstance(value, dict):
            raise InputError(f"{path} line {i} must be a JSON object or null")
        out.append(value or {})
    return out


def filter_mask(columns: dict[str, np.ndarray], spec: dict, rows: int) -> np.ndarray:
    """Rows matching every condition: {"lang": "en", "year": {">=": 2020}, "tag": ["a", "b"]}."""
    mask = np.ones(rows, dtype=bool)
    for name, want in spec.items():
        if name not in columns:
            raise InputError(f"filter uses unknown column {name!r}; have {sorted(columns)}")
        col = columns[name]
        tests = want if isinstance(want, dict) else {"in" if isinstance(want, list) else "=": want}
        for op, value in tests.items():
            if op != "in" and op not in _OPS:
                raise InputError(f"unknown filter operator {op!r}; use in, {', '.join(_OPS)}")
            values = value if op == "in" else [value]
            text = col.dtype.kind in "US"
            if any(isinstance(v, str) != text for v in values):
                kind = "text" if text else "numeric"
                raise InputError(f"column {name!r} is {kind}, but the filter value is {value!r}")
            mask &= np.isin(col, values) if op == "in" else _OPS[op](col, value)
    return mask


def build_filters(columns: dict[str, np.ndarray], specs: list[dict], rows: int, queries: int):
    """(masks, filter_of) for Problem. Equal filters share one mask. (None, None) if all empty."""
    for name, col in columns.items():
        if col.shape != (rows,):
            raise InputError(
                f"metadata column {name!r} has {len(col)} values for {rows} embeddings"
            )
    if len(specs) != queries:
        raise InputError(f"there are {len(specs)} filters for {queries} queries")
    masks, seen, which = [], {}, np.full(queries, -1, np.int64)
    for i, spec in enumerate(specs):
        if not spec:
            continue
        key = json.dumps(spec, sort_keys=True)
        if key not in seen:
            seen[key] = len(masks)
            masks.append(filter_mask(columns, spec, rows))
        which[i] = seen[key]
    return (np.array(masks), which) if masks else (None, None)
