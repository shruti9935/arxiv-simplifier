"""Page styling that Streamlit's own theme settings cannot do. Colours come from .streamlit/config.toml."""

import zlib

import streamlit as st


def colour(name: str) -> str:
    """A theme colour that follows the visitor's light or dark mode."""
    return f"light-dark({st.get_option(f'theme.light.{name}')}, {st.get_option(f'theme.dark.{name}')})"


def css() -> str:
    return (f"<style>.stApp {{--accent: {colour('primaryColor')}; --tint: {colour('secondaryBackgroundColor')}}}"
            f"{RULES}</style>")


RULES = """
/* Streamlit hosting lays a solid 60px bar over the top of the page and a badge over the bottom corner */
.stMainBlockContainer {padding-top: 5rem; padding-bottom: 5rem; max-width: 1280px}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {color: inherit; opacity: 1}
[data-testid="stCaptionContainer"] p {opacity: .74}

/* the "Results updated" message never blocks a click, and goes away even with the pointer on it */
[data-testid="stToastContainer"], [data-testid="stToastContainer"] * {pointer-events: none}
.st-key-results {scroll-margin-top: 4.75rem}
.st-key-results .stText * {font-weight: 600; white-space: normal; overflow-wrap: anywhere; font-family: inherit}
h1 {font-size: 2rem !important; padding: 0 !important}
blockquote {color: inherit !important; opacity: .85}

/* results: the whole card can be clicked, not just the title */
[class*="st-key-card-"] {position: relative; gap: .3rem; padding: .8rem 1rem}
[class*="st-key-card-"]:hover {border-color: var(--accent)}
[class*="st-key-card-"] button {padding: 0; min-height: 0; text-align: left; justify-content: flex-start}
[class*="st-key-card-"] button > div {justify-content: flex-start}
[class*="st-key-card-"] button p {font-weight: 600; line-height: 1.4; white-space: normal; text-align: left}
[class*="st-key-card-"] button::after {content: ""; position: absolute; inset: 0}
[class*="st-key-card-"] button:focus-visible::after {outline: 2px solid var(--accent); border-radius: 6px}
[class*="st-key-card-"] .stElementContainer, [class*="st-key-card-"] .stElementContainer * {position: static}

[class*="st-key-paper-"] h2 {font-size: 1.6rem; line-height: 1.3; padding-top: 0}
[class*="st-key-paper-"] h3 {font-size: 1.08rem; padding: .5rem 0 .25rem}
.st-key-summary {background: var(--tint); border-radius: 6px; padding: 1rem 1.2rem}
.st-key-summary p {font-size: 1.15rem; line-height: 1.5}

/* wide screens: the open paper stays in view while the list scrolls */
@media (min-width: 641px) {
  .st-key-back {display: none}
  [data-testid="stLayoutWrapper"]:has(> [class*="st-key-paper-"]) {position: sticky; top: 4.75rem}
  [class*="st-key-paper-"] {max-height: calc(100vh - 5.75rem); overflow-y: auto; flex-wrap: nowrap; scroll-margin: 4.75rem 0 1rem}
  [class*="st-key-paper-"] > * {flex-shrink: 0}
}
/* phones: either the list or one paper, never both */
@media (max-width: 640px) {
  [data-testid="stToastContainer"] {top: auto !important; bottom: 4rem}
  .st-key-view-list .stColumn:has([class*="st-key-paper-"]) {display: none}
  .st-key-view-paper .stColumn:has(.st-key-results) {display: none}
  .stApp:has(.st-key-view-paper) .st-key-controls {display: none}
}
"""


def card_class(paper_id: str) -> str:
    """The class Streamlit gives to the container whose key is card-<paper id>."""
    return "st-key-card-" + "".join(c if c.isalnum() or c in "-_" else "-" for c in paper_id)


def mark_open(paper_id: str) -> str:
    """Highlight the open paper's card. Phones show the list on its own, so nothing is open there."""
    return (f"<style>@media (min-width: 641px) {{.{card_class(paper_id)} "
            "{border-color: var(--accent); background: var(--tint)}}</style>")


def fade_in(paper_ids: list[str]) -> str:
    """Fade the list in whenever it holds different papers, so a change is easy to notice."""
    name = f"updated-{zlib.crc32(' '.join(paper_ids).encode())}"
    return (f"<style>@keyframes {name} {{from {{opacity: .15}}}} @media (prefers-reduced-motion: no-preference) "
            f"{{.st-key-results {{animation: {name} .6s ease-out}}}}</style>")


def scroll(opened: str | None, last: str | None, searches: int) -> str:
    """Bring a newly opened paper fully into view. On a phone, going back returns to the same place in the list.

    After a click on Search there, move down to the results if the filters have pushed them off the screen.
    """
    phone = "if (window.innerWidth <= 640) "
    if opened:
        move = (phone + "document.querySelector('[data-testid=\"stMain\"]')?.scrollTo(0, 0); "
                "else document.querySelector('[class*=\"st-key-paper-\"]')?.scrollIntoView({block: 'nearest'})")
    elif last:
        move = phone + f"document.querySelector('.{card_class(last)}')?.scrollIntoView({{block: 'center'}})"
    elif searches:
        move = (phone + "{ const r = document.querySelector('.st-key-results'); "
                "if (r && r.getBoundingClientRect().top > window.innerHeight * .7) r.scrollIntoView() }")
    else:
        move = ""
    return f"<script>/* {opened} {searches} */ setTimeout(() => {{ {move} }}, 150)</script>"
