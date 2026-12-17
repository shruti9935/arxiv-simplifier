from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).resolve().parent.parent / "streamlit_app.py")


def test_search_then_open_a_paper():
    page = AppTest.from_file(PAGE, default_timeout=120).run()
    page.text_input(key="query").set_value("how black holes form").run()
    assert not page.exception
    opens = [b for b in page.button if b.key and b.key.startswith("open-")]
    assert len(opens) == 12
    opens[1].click().run()
    assert not page.exception
    assert any(b.label == "Explain this paper" for b in page.button)


def shown(page):
    return [b.key.removeprefix("open-") for b in page.button if b.key and b.key.startswith("open-")]


def test_filters_narrow_the_results_and_can_be_cleared():
    page = AppTest.from_file(PAGE, default_timeout=120).run()
    assert not shown(page)
    page.selectbox(key="subject").set_value("Computer Science").run()
    page.multiselect(key="topics").set_value(["cs.CV"]).run()
    page.text_input(key="words").set_value("cancer").run()
    assert not page.exception and shown(page)  # works with no search text

    page.selectbox(key="subject").set_value("Economics").run()  # cs.CV is not an economics topic
    assert not page.exception and page.multiselect(key="topics").value == []

    page.text_input(key="author").set_value("zzzz").run()
    assert not page.exception and not shown(page) and page.info

    next(b for b in page.button if b.label == "Clear filters").click().run()
    assert not page.exception and not shown(page)
    assert page.selectbox(key="subject").value == "All subjects" and page.text_input(key="author").value == ""


def test_date_range_can_be_set_and_cleared():
    page = AppTest.from_file(PAGE, default_timeout=120).run()
    page.text_input(key="query").set_value("how black holes form").run()
    page.select_slider(key="months").set_value((date(2025, 1, 1), date(2025, 3, 1))).run()
    assert not page.exception and len(shown(page)) == 12
    assert any("pass your filters" in c.value for c in page.caption)
    next(b for b in page.button if b.label == "Clear filters").click().run()
    assert not page.exception
    assert not any("pass your filters" in c.value for c in page.caption)


def test_show_more_adds_results_and_a_new_search_starts_again():
    page = AppTest.from_file(PAGE, default_timeout=120).run()
    page.text_input(key="query").set_value("how black holes form").run()
    next(b for b in page.button if b.label == "Show more").click().run()
    assert not page.exception and len(shown(page)) == 24
    page.text_input(key="query").set_value("why do prices rise").run()
    assert not page.exception and len(shown(page)) == 12


def test_browse_a_subject_then_go_home():
    page = AppTest.from_file(PAGE, default_timeout=120).run()
    page.button(key="browse-Economics").click().run()
    assert not page.exception and len(shown(page)) == 12
    page.button(key="home").click().run()
    assert not page.exception and not shown(page)


def test_search_button_always_answers():
    page = AppTest.from_file(PAGE, default_timeout=120).run()
    page.button(key="search").click().run()  # nothing typed yet
    assert not page.exception and "Type what you want" in page.toast[0].value

    page.text_input(key="query").set_value("how black holes form").run()
    first = shown(page)
    page.button(key=f"open-{first[3]}").click().run()
    assert page.session_state.paper_id == first[3]
    page.button(key="search").click().run()  # same words: back to the best result, and say so
    assert not page.exception and shown(page) == first and page.session_state.paper_id is None
    assert page.toast[0].value == "Results updated"

    page.text_input(key="words").set_value("mass").run()
    assert not page.toast and shown(page) != first
    page.button(key="search").click().run()
    assert not page.exception and page.toast[0].value.startswith("Results updated: 12 of")
