"""arXiv Simplifier: search research papers by meaning and read them in plain English."""
import os

import streamlit as st

from app.explain import LEVELS, ExplainError, explain
from app.search import Index

st.set_page_config(page_title="arXiv Simplifier", page_icon="📄", layout="wide")

try:  # on Streamlit hosting the key lives in the app's secrets
    for name in ("GEMINI_API_KEY", "GEMINI_MODELS", "DAILY_LIMIT"):
        if name in st.secrets:
            value = st.secrets[name]
            os.environ[name] = ",".join(value) if name == "GEMINI_MODELS" and not isinstance(value, str) else str(value)
except FileNotFoundError:
    pass

EXAMPLES = ["AI that detects cancer", "why do prices rise", "how black holes form", "predicting stock crashes"]


@st.cache_resource(show_spinner="Loading papers...")
def get_index() -> Index:
    return Index.load()


index = get_index()
state = st.session_state
state.setdefault("paper_id", None)
state.setdefault("query", "")


def open_paper(paper_id):
    state.paper_id = paper_id


def use_example(text):
    state.query, state.paper_id = text, None


def plain(text: str) -> str:
    """Stop Streamlit reading dollar amounts as maths."""
    return text.replace("$", "\\$")


def meta(paper) -> str:
    return f"{paper['subject']} · {paper['published']:%d %b %Y} · arXiv:{paper['id']}"


def search_controls():
    left, right = st.columns([3, 1])
    left.text_input("What do you want to learn about?", key="query",
                    placeholder="Describe it in your own words", on_change=open_paper, args=(None,))
    subjects = ["All subjects", *sorted(index.papers["subject"].unique())]
    subject = right.selectbox("Subject", subjects)
    if not state.query.strip():
        st.caption("Try one of these")
        with st.container(horizontal=True):
            for example in EXAMPLES:
                st.button(example, on_click=use_example, args=(example,))
        return index.papers.head(0)
    return index.search(state.query, None if subject == "All subjects" else subject, k=12)


def show_paper(paper):
    st.subheader(paper["title"])
    st.caption(meta(paper))
    st.caption(paper["authors"][:200] + ("..." if len(paper["authors"]) > 200 else ""))
    st.markdown(f"[Read the original on arXiv](https://arxiv.org/abs/{paper['id']})")
    level = st.segmented_control("Explain it for a", list(LEVELS), default="Student", key="level") or "Student"
    full = st.toggle("Use the full paper, not only the abstract (slower)", key=f"full-{paper['id']}")

    wanted = (paper["id"], level, full)
    if st.button("Explain this paper", type="primary"):
        state.wanted = wanted
    if state.get("wanted") == wanted:
        try:
            with st.spinner("Reading the full paper..." if full else "Reading the abstract..."):
                result, model = explain(paper.to_dict(), level, full)
        except ExplainError as error:
            st.error(str(error))
        else:
            show_explanation(result, model, full)
    with st.expander("Original abstract"):
        st.write(paper["abstract"])


def show_explanation(result, model, full):
    st.info(plain(result.one_line))
    for heading, text in [("The problem", result.problem), ("What they did", result.method),
                          ("What they found", result.findings), ("Why it matters", result.why_it_matters),
                          ("Limits", result.limits)]:
        st.markdown(f"**{heading}**")
        st.write(plain(text))
    if result.terms:
        st.markdown("**Hard words**")
        for item in result.terms:
            st.markdown(f"- **{plain(item.term)}**: {plain(item.meaning)}")
    if result.quotes:
        st.markdown("**From the paper itself**")
        for quote in result.quotes:
            st.markdown(f"> {quote}")
    st.caption(f"Written by AI ({model}) from the {'full paper' if full else 'abstract only'}. "
               "Quotes are checked against the paper's text. Check the original before relying on this.")


def selected():
    match = index.papers[index.papers["id"] == state.paper_id]
    return None if match.empty else match.iloc[0]


def results_and_paper():
    results = search_controls()
    if results.empty:
        return
    left, right = st.columns([2, 3], gap="large")
    with left:
        current = state.paper_id or results.iloc[0]["id"]
        for _, row in results.iterrows():
            with st.container(border=True):
                st.markdown(f"**{row['title']}**")
                st.caption(meta(row))
                is_open = row["id"] == current
                st.button("Showing" if is_open else "Open", key=f"open-{row['id']}", on_click=open_paper,
                          args=(row["id"],), disabled=is_open)
    with right, st.container(border=True):
        paper = selected()
        show_paper(results.iloc[0] if paper is None else paper)


st.title("arXiv Simplifier")
st.caption(f"Search {len(index.papers):,} research papers by meaning, then read them in plain English.")
results_and_paper()
