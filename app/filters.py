"""Optional filters: which of the papers may appear in the results."""
import re
import unicodedata
from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd


def fold(text: str) -> str:
    """Lower case without accents, so 'Muller' finds 'Müller'."""
    if text.isascii():  # most papers, and much quicker
        return text.lower()
    letters = unicodedata.normalize("NFKD", text)
    return "".join(c for c in letters if not unicodedata.combining(c)).casefold()


@dataclass(frozen=True)
class Filters:
    subject: str | None = None
    topics: tuple[str, ...] = ()
    since: date | None = None
    until: date | None = None
    author: str = ""
    words: str = ""

    def mask(self, papers: pd.DataFrame) -> np.ndarray:
        """True for every paper that passes all the filters that are set."""
        keep = np.ones(len(papers), dtype=bool)
        if self.subject:
            keep &= (papers["subject"] == self.subject).to_numpy()
        if self.topics:
            keep &= papers["category"].isin(self.topics).to_numpy()
        if self.since:
            keep &= (papers["published"] >= self.since).to_numpy()
        if self.until:
            keep &= (papers["published"] <= self.until).to_numpy()
        # text is checked only on the papers still left, which keeps it quick
        for name in fold(self.author).split():
            rows = np.flatnonzero(keep)
            keep[rows] = [name in fold(a) for a in papers["authors"].iloc[rows]]
        for word in fold(self.words).split():
            whole_word = re.compile(rf"(?<!\w){re.escape(word)}(?!\w)")
            rows = np.flatnonzero(keep)
            texts = map(fold, papers["title"].iloc[rows] + " " + papers["abstract"].iloc[rows])
            keep[rows] = [word in text and bool(whole_word.search(text)) for text in texts]
        return keep
