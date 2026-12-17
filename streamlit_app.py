"""arXiv Simplifier: search research papers by meaning and read them in plain English."""
import os

import pandas as pd
import streamlit as st

from app.explain import LEVELS, ExplainError, explain
from app.filters import Filters
from app.search import Index
from app.style import css, fade_in, mark_open, scroll
from app.topics import topic_name

st.set_page_config(page_title="arXiv Simplifier", page_icon="📄", layout="wide")

try:  # on Streamlit hosting the key lives in the app's secrets
    for name in ("GEMINI_API_KEY", "GEMINI_MODELS", "DAILY_LIMIT"):
        if name in st.secrets:
            value = st.secrets[name]
            os.environ[name] = ",".join(value) if name == "GEMINI_MODELS" and not isinstance(value, str) else str(value)
except FileNotFoundError:
    pass

EXAMPLES = ["AI that detects cancer", "Why do prices rise?", "How black holes form", "Predicting stock crashes"]
PAGE = 12  # results added at a time


@st.cache_resource(show_spinner="Loading papers...")
def get_index() -> Index:
    """Loaded once and shared by everyone using the app."""
    return Index.load()


index = get_index()
state = st.session_state
for name, value in {"paper_id": None, "last_paper": None, "query": "", "shown": PAGE, "searches": 0}.items():
    state.setdefault(name, value)


def open_paper(paper_id):
    state.paper_id = state.last_paper = paper_id


def back_to_list():
    state.paper_id = None


def new_results():
    """Anything that changes the list starts again from its top."""
    state.paper_id, state.last_paper, state.shown = None, None, PAGE


def search_clicked():
    """Always start again from the best result, even when the words and filters are the same as before."""
    new_results()
    state.searches += 1
    state.confirm = True


def show_more():
    state.shown += PAGE


def use_example(text):
    state.query = text
    new_results()


def browse(subject):
    state.subject = subject
    new_results()


def plain(text: str) -> str:
    """Stop Streamlit reading dollar amounts as maths."""
    return text.replace("$", "\\$")


def meta(paper) -> str:
    return f"{paper['subject']} · {paper['published']:%d %b %Y} · arXiv:{paper['id']}"


ALL = "All subjects"
SUBJECTS = sorted(index.papers["subject"].unique())
MONTHS = [d.date() for d in pd.date_range(index.papers["published"].min().replace(day=1),
                                          index.papers["published"].max(), freq="MS")]
NO_FILTERS = {"topics": [], "months": (MONTHS[0], MONTHS[-1]), "author": "", "words": "",
              "order": "Best match"}
for name, value in NO_FILTERS.items():
    if name != "months":  # a range slider has to be given its starting range directly
        state.setdefault(name, value)


def topics_in(subject) -> list[str]:
    papers = index.papers if subject == ALL else index.papers[index.papers["subject"] == subject]
    return sorted(papers["category"].unique(), key=topic_name)


def subject_changed():
    state.topics = [t for t in state.topics if t in topics_in(state.subject)]
    new_results()


def clear_filters():
    state.subject = ALL
    state.update(NO_FILTERS)
    new_results()


def go_home():
    state.query = ""
    clear_filters()


def more_filters():
    with st.expander("More filters", icon=":material/tune:"):
        left, right = st.columns(2, gap="medium")
        left.multiselect("Topic", topics_in(state.subject), key="topics", format_func=topic_name,
                         placeholder="Any topic", on_change=new_results)
        right.select_slider("Published between", MONTHS, value=NO_FILTERS["months"], key="months",
                            format_func=lambda month: f"{month:%b %Y}", on_change=new_results)
        left.text_input("Author", key="author", placeholder="For example, Kelly", on_change=new_results)
        right.text_input("Must include these words", key="words", placeholder="For example, climate",
                         help="Every word must appear in the title or abstract.", on_change=new_results)


def search_controls() -> Filters:
    left, middle, right = st.columns([6, 1.2, 2], vertical_alignment="bottom")
    left.text_input("What do you want to learn about?", key="query",
                    placeholder="Describe it in your own words", on_change=new_results)
    middle.button("Search", key="search", type="primary", width="stretch", icon=":material/search:",
                  on_click=search_clicked)
    right.selectbox("Subject", [ALL, *SUBJECTS], key="subject", on_change=subject_changed)
    more_filters()

    first, last = state.months
    return Filters(
        subject=None if state.subject == ALL else state.subject,
        topics=tuple(state.topics),
        since=None if first == MONTHS[0] else first,
        until=None if last == MONTHS[-1] else (last + pd.offsets.MonthEnd(1)).date(),
        author=state.author.strip(),
        words=state.words.strip(),
    )


def welcome():
    st.markdown("**Try a search**")
    with st.container(horizontal=True):
        for example in EXAMPLES:
            st.button(example, on_click=use_example, args=(example,))
    st.markdown("**Or browse the newest papers in a subject**")
    with st.container(horizontal=True, gap="xsmall"):
        for subject in SUBJECTS:
            st.button(subject, key=f"browse-{subject}", on_click=browse, args=(subject,))
    st.space("small")
    for column, (title, text) in zip(st.columns(3, gap="medium"), [
        ("Search by meaning", "Use everyday words. You don't need the paper's exact title or technical terms."),
        ("Choose your level", "Get the same paper explained for a beginner, a student or an expert."),
        ("Check the source", "Quotes are matched against the paper's text, and the original is one click away."),
    ]):
        with column:
            st.markdown(f"**{title}**")
            st.caption(text)


def show_paper(paper):
    st.button("Back to results", key="back", on_click=back_to_list, icon=":material/arrow_back:")
    st.header(paper["title"], anchor=False)
    authors = paper["authors"]
    st.caption(authors[:200] + ("..." if len(authors) > 200 else ""))
    with st.container(horizontal=True, vertical_alignment="center"):
        st.caption(meta(paper), width="content")
        st.markdown(f"[Read the original on arXiv](https://arxiv.org/abs/{paper['id']})", width="content")

    with st.container(horizontal=True, gap="medium"):
        level = st.segmented_control("Explain it for a", list(LEVELS), default="Student", key="level", required=True)
        source = st.segmented_control("Based on", ["Abstract", "Full paper"], default="Abstract", key="source",
                                      required=True, help="The full paper gives more detail but takes longer.")
    full = source == "Full paper"

    # once a paper is explained, changing the level or source explains it again straight away
    if state.get("explaining") != paper["id"]:
        st.button("Explain this paper", type="primary", icon=":material/auto_awesome:",
                  on_click=state.update, args=({"explaining": paper["id"]},))
        st.subheader("Abstract", anchor=False)
        st.write(paper["abstract"])
        return
    try:
        with st.spinner("Reading the full paper. This can take a minute..." if full else "Reading the abstract..."):
            result, model = explain(paper.to_dict(), level, full)
    except ExplainError as error:
        st.error(str(error))
        st.button("Try again")
    else:
        show_explanation(result, model, full)
    with st.expander("Original abstract"):
        st.write(paper["abstract"])


def show_explanation(result, model, full):
    with st.container(key="summary"):
        st.markdown(plain(result.one_line))
    for heading, text in [("The problem", result.problem), ("What they did", result.method),
                          ("What they found", result.findings), ("Why it matters", result.why_it_matters),
                          ("Limits", result.limits)]:
        st.subheader(heading, anchor=False)
        st.write(plain(text))
    if result.terms:
        st.subheader("Key terms", anchor=False)
        st.markdown("\n".join(f"- **{plain(t.term)}**: {plain(t.meaning)}" for t in result.terms))
    if result.quotes:
        st.subheader("In the authors' words", anchor=False)
        for quote in result.quotes:
            st.markdown(f"> {quote}")
    st.caption(f"Written by AI ({model}) from the {'full paper' if full else 'abstract only'}. "
               "Quotes are checked against the paper's text. Check the original before relying on this.")


def selected():
    match = index.papers[index.papers["id"] == state.paper_id]
    return None if match.empty else match.iloc[0]


def results_heading(count: int) -> str:
    papers = "paper" if count == 1 else "papers"
    query = " ".join(state.query.split())
    if not query:
        return f"{count} newest {papers}"
    return f"{count} closest {papers} for “{query[:60]}{'...' if len(query) > 60 else ''}”"


def result_list(results, total, current):
    searching = bool(state.query.strip())
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.text(results_heading(len(results)), width="content")
        if searching:
            st.segmented_control("Order", ["Best match", "Newest first"], key="order", required=True,
                                 label_visibility="collapsed", on_change=back_to_list)
    for _, row in results.iterrows():
        with st.container(border=True, key=f"card-{row['id']}"):
            st.button(row["title"], key=f"open-{row['id']}", on_click=open_paper, args=(row["id"],), type="tertiary")
            st.caption(meta(row))
    if len(results) < total:
        st.button("Show more", on_click=show_more, width="stretch")
    st.html(mark_open(current))


def page():
    st.html(css())
    with st.container(key="controls"):
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.title("arXiv Simplifier", anchor=False, width="content")
            start_over = st.empty()
        st.caption("Find a research paper by meaning, then read it in plain English.")
        filters = search_controls()
        filtering = filters != Filters()
        if filtering or state.query.strip():
            start_over.button("Start over", key="home", type="tertiary", on_click=go_home, icon=":material/refresh:")
        total = int(filters.mask(index.papers).sum()) if filtering else len(index.papers)
        if filtering:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.caption(f"{total:,} of {len(index.papers):,} papers pass your filters", width="content")
                st.button("Clear filters", on_click=clear_filters, type="tertiary", icon=":material/close:")
    confirm = state.pop("confirm", False)
    if not total:
        st.info("No papers pass all of these filters. Try removing one.")
    elif not state.query.strip() and not filtering:
        if confirm:
            st.toast("Type what you want to learn about, or choose a filter.", icon=":material/info:")
        welcome()
    else:
        results = index.search(state.query, filters, k=state.shown, newest=state.order == "Newest first")
        if confirm:
            st.toast(f"Results updated: {len(results)} of {total:,} matching papers" if filtering else "Results updated",
                     icon=":material/check:")
        opened = selected()
        paper = results.iloc[0] if opened is None else opened
        with st.container(key="view-list" if opened is None else "view-paper"):
            left, right = st.columns([2, 3], gap="medium")
            with left, st.container(key="results"):
                result_list(results, total, paper["id"])
            with right, st.container(border=True, key=f"paper-{paper['id']}"):
                show_paper(paper)
        st.html(fade_in(list(results["id"])))
        st.html(scroll(state.paper_id, state.last_paper, state.searches), unsafe_allow_javascript=True)
    st.divider()
    st.caption(f"A sample of {len(index.papers):,} arXiv papers across {len(SUBJECTS)} subjects, published "
               f"{index.papers['published'].min():%b %Y} to {index.papers['published'].max():%b %Y}. "
               "Not affiliated with arXiv.")


page()
