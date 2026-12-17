from datetime import date

import pandas as pd
import pytest

from app.filters import Filters
from app.search import PAPERS
from app.topics import TOPICS

SAMPLE = pd.DataFrame([
    ("a", "Climate risk", "Banks and floods.", "Anna Müller, Li Wei", "q-fin.RM", "Quantitative Finance", date(2025, 1, 31)),
    ("b", "Training nets", "We train models.", "Li Ming", "cs.LG", "Computer Science", date(2025, 2, 1)),
    ("c", "Seeing rain", "A climate model for rain.", "Bo Wei", "cs.CV", "Computer Science", date(2026, 3, 5)),
], columns=["id", "title", "abstract", "authors", "category", "subject", "published"])


@pytest.mark.parametrize("filters, expected", [
    (Filters(), "abc"),
    (Filters(subject="Computer Science"), "bc"),
    (Filters(topics=("cs.CV", "q-fin.RM")), "ac"),
    (Filters(since=date(2025, 2, 1)), "bc"),
    (Filters(until=date(2025, 1, 31)), "a"),
    (Filters(author="muller"), "a"),
    (Filters(author="li wei"), "a"),
    (Filters(words="CLIMATE"), "ac"),
    (Filters(words="climate rain"), "c"),
    (Filters(words="train"), "b"),
    (Filters(words="rai"), ""),
    (Filters(words="c++ ("), ""),
    (Filters(subject="Computer Science", words="climate", author="wei"), "c"),
])
def test_filters(filters, expected):
    assert "".join(SAMPLE["id"][filters.mask(SAMPLE)]) == expected


def test_every_topic_in_the_data_has_a_name():
    assert set(pd.read_parquet(PAPERS)["category"]) <= set(TOPICS)
