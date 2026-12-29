import numpy as np
import pytest


def clustered(n, d, seed=0, clusters=32, noise=0.35):
    """Gaussian blobs: a rough stand-in for real embeddings, which are never uniform."""
    rng = np.random.default_rng(seed)
    centers = np.random.default_rng(1234).normal(size=(clusters, d))
    rows = centers[rng.integers(clusters, size=n)] + noise * rng.normal(size=(n, d))
    return rows.astype(np.float32)


@pytest.fixture(scope="session")
def data():
    return clustered(3000, 48, seed=1), clustered(40, 48, seed=2)
