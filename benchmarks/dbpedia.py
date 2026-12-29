"""Real text embeddings with filters taken from the articles themselves.

Data: the first file of https://huggingface.co/datasets/KShivendu/dbpedia-entities-openai-1M (MIT),
revision af9b8869cc2d8debbd254d77737865bb09a2067f: 38,462 DBpedia articles embedded with OpenAI's
text-embedding-ada-002, 1,536 dimensions. Needs `pip install pyarrow`. The last 462 articles are
held out as queries.
"""

import re

import numpy as np
import pyarrow.parquet as pq

from need_vector_index import Problem, build_filters

TOPICS = [
    "species",
    "album",
    "film",
    "village",
    "river",
    "school",
    "football",
    "railway",
    "company",
    "novel",
]
BASE = 38_000


def _topic(text):
    words = set(re.findall(r"[a-z]+", text.lower()))
    return next((t for t in TOPICS if t in words), "other")


def _year(text):
    found = re.search(r"\b(1[5-9]\d\d|20[0-2]\d)\b", text)
    return float(found[1]) if found else 0.0


def load(path, filtered):
    table = pq.read_table(path, columns=["text", "openai"])
    vectors = table["openai"].combine_chunks()
    vectors = vectors.values.to_numpy(zero_copy_only=False).astype(np.float32)
    vectors = vectors.reshape(len(table), -1)
    base, queries = vectors[:BASE], vectors[BASE:]
    if not filtered:
        return Problem(base, queries, 10, "cosine")
    texts = table["text"].to_pylist()
    topics, years = [_topic(t) for t in texts], [_year(t) for t in texts]
    columns = {
        "topic": np.array(topics[:BASE]),
        "year": np.array(years[:BASE]),
        "words": np.array([len(t.split()) for t in texts[:BASE]], dtype=float),
    }
    specs = []
    for i in range(BASE, len(texts)):  # four kinds of query, in turn
        decade = years[i] // 10 * 10
        specs.append(
            [
                {"topic": topics[i]},
                {"year": {">=": decade, "<": decade + 10}} if decade else {"year": 0.0},
                {"topic": topics[i], "words": {"<=": 40}},
                {},
            ][i % 4]
        )
    masks, which = build_filters(columns, specs, BASE, len(specs))
    return Problem(base, queries, 10, "cosine", masks, which)
