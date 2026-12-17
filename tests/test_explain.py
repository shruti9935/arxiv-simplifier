import json
from types import SimpleNamespace

import pytest

from app import explain as ex
from app import gemini

ABSTRACT = "We train a small network on scans. It finds 91% of tumours in the held-out test set."
PAPER = {"id": "2601.00001", "title": "Finding tumours", "abstract": ABSTRACT}


ANSWER = dict(one_line="a", problem="b", method="c", findings="d", why_it_matters="e", limits="f", terms=[], quotes=[])


class ApiError(Exception):
    def __init__(self, code, message="error"):
        super().__init__(message)
        self.status_code = code


def good(**changes):
    return SimpleNamespace(status="completed", output_text=json.dumps(ANSWER | changes))


class FakeClient:
    """Plays back one outcome per model name; models not listed answer normally."""

    def __init__(self, **outcomes):
        self.asked, self.outcomes = [], outcomes
        self.interactions = SimpleNamespace(create=self.create)

    def create(self, model, **kwargs):
        self.asked.append(model)
        outcome = self.outcomes.get(model, good())
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture(autouse=True)
def clean_start(tmp_path, monkeypatch):
    monkeypatch.setattr(ex, "CACHE", tmp_path)
    monkeypatch.setattr(gemini, "_resting_until", {})
    monkeypatch.setenv("GEMINI_MODELS", "one, two, three")


def test_invented_quotes_are_removed():
    real = "It finds 91% of tumours in the held-out test set."
    client = FakeClient(one=good(quotes=[real, "It finds 99% of tumours in the held-out test set."]))
    assert ex.explain(PAPER, "Student", client=client)[0].quotes == [real]


def test_quotes_match_across_pdf_line_breaks():
    assert ex.verified_quotes(["finds tumours in the test set"], "It finds tu-\nmours in  the test\nset.")


def test_second_request_is_saved():
    client = FakeClient()
    assert ex.explain(PAPER, "Student", client=client) == ex.explain(PAPER, "Student", client=client)
    assert client.asked == ["one"]


def test_each_level_gets_its_own_explanation():
    client = FakeClient()
    ex.explain(PAPER, "Beginner", client=client)
    ex.explain(PAPER, "Expert", client=client)
    assert len(client.asked) == 2


def test_daily_limit_stops_new_calls(monkeypatch):
    monkeypatch.setattr(ex, "DAILY_LIMIT", 1)
    client = FakeClient()
    ex.explain(PAPER, "Beginner", client=client)
    with pytest.raises(ex.ExplainError, match="limit"):
        ex.explain(PAPER, "Expert", client=client)
    assert len(client.asked) == 1


@pytest.mark.parametrize("problem", [
    ApiError(429), ApiError(503), ApiError(404), TimeoutError(),
    SimpleNamespace(status="incomplete", output_text="{"),
    SimpleNamespace(status="completed", output_text="{"),
])
def test_falls_back_to_the_next_model(problem):
    client = FakeClient(one=problem)
    assert ex.explain(PAPER, "Student", client=client)[1] == "two"
    assert client.asked == ["one", "two"]


@pytest.mark.parametrize("problem", [ApiError(429), ApiError(503), TimeoutError()])
def test_limited_or_slow_model_goes_last_for_a_minute(problem):
    client = FakeClient(one=problem)
    ex.explain(PAPER, "Beginner", client=client)
    assert gemini.models_to_try() == ["two", "three", "one"]


def test_all_models_at_their_limit(tmp_path):
    client = FakeClient(one=ApiError(429), two=ApiError(429), three=ApiError(429))
    with pytest.raises(ex.ExplainError, match="Every Gemini model"):
        ex.explain(PAPER, "Student", client=client)
    assert client.asked == ["one", "two", "three"]
    assert not list(tmp_path.glob("*.json"))


def test_wrong_key_stops_at_once():
    client = FakeClient(one=ApiError(400, "API key not valid. Please pass a valid API key."))
    with pytest.raises(ex.ExplainError, match="not valid"):
        ex.explain(PAPER, "Student", client=client)
    assert client.asked == ["one"]


def test_missing_key_has_a_clear_message(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ex.ExplainError, match="No Gemini API key"):
        ex.explain(PAPER, "Student")
