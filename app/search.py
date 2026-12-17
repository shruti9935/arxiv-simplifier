"""Search by meaning: text -> 384 numbers -> closest papers."""
from pathlib import Path

import numpy as np
import pandas as pd
from fastembed import TextEmbedding

from app.filters import Filters
from app.latex import clean

ROOT = Path(__file__).resolve().parent.parent
PAPERS = ROOT / "data" / "papers.parquet"
VECTORS = ROOT / "data" / "vectors.npy"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def load_model() -> TextEmbedding:
    return TextEmbedding(MODEL, cache_dir=str(ROOT / "cache" / "models"))


def embed(model: TextEmbedding, texts: list[str]) -> np.ndarray:
    """One unit-length row per text, so a dot product is the cosine similarity."""
    vectors = np.array(list(model.embed(texts, batch_size=64)), dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


class Index:
    def __init__(self, papers: pd.DataFrame, vectors: np.ndarray, model: TextEmbedding):
        if len(papers) != len(vectors):
            raise ValueError("papers and vectors do not match; run scripts/build_index.py")
        self.papers, self.vectors, self.model = papers, vectors, model

    @classmethod
    def load(cls) -> "Index":
        # stored as float16 to keep the file small for GitHub
        vectors = np.load(VECTORS).astype(np.float32)
        papers = pd.read_parquet(PAPERS)
        for column in ("title", "abstract", "authors"):
            papers[column] = papers[column].map(clean)
        return cls(papers, vectors, load_model())

    def search(self, query: str, filters: Filters = Filters(), k: int = 10, newest: bool = False) -> pd.DataFrame:
        """Up to k papers that pass the filters, with a `score`.

        With a query: the closest in meaning, best first (or those same papers, newest first).
        Without one: the newest papers that pass the filters.
        """
        rows = np.flatnonzero(filters.mask(self.papers))
        if query.strip():
            scores = self.vectors[rows] @ embed(self.model, [query])[0]
            best = np.argsort(-scores)[:k]
            found = self.papers.iloc[rows[best]].assign(score=scores[best])
        else:
            found, newest = self.papers.iloc[rows].assign(score=np.nan), True
        if newest:
            found = found.sort_values("published", ascending=False, kind="stable")
        return found.head(k)
