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
