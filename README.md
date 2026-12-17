# arXiv Simplifier

Search research papers in your own words, then read them in plain English.

![Search results on the left, the explanation on the right](docs/screenshot.png)

## What it does

1. **Search by meaning.** Type "AI that detects cancer" and it also finds papers that say "tumour classification".
2. **Filter, if you want to.** Narrow results by subject, topic, date, author or words that must appear. You can also browse with filters alone.
3. **Explain.** Each paper is broken into the problem, the method, the findings, why it matters, its limits and the hard words, for a beginner, a student or an expert.
4. **Show the evidence.** Each explanation can quote the paper. A quote is shown only if the app finds it in the paper's text.

## How it works

```mermaid
flowchart TD
    A[arXiv papers] --> B[Hugging Face dataset<br/>3.2 million papers]
    B -->|build_data.py, once| C[20,000 papers<br/>2,500 per subject]
    C -->|build_index.py, once| D[384 numbers per paper<br/>all-MiniLM-L6-v2]
    Q[User's search] --> E[Closest papers]
    D --> E
    E -->|user opens one| F[Gemini explains it]
    P[Full PDF from arXiv<br/>optional] --> F
    F --> G[Quotes checked against the paper]
```

## When a model hits its limit

Gemini's free tier limits each model separately. The app tries these in order and moves on when one is over its limit, busy, removed or returns an incomplete answer:

`gemini-3.5-flash-lite` → `gemini-4-hydrogen` → `gemini-3.6-flash` → `gemini-3.8-flash`

Flash-Lite goes first because it answered in 2 to 5 seconds in my tests, while the larger free models took 45 to 90 seconds or timed out.

Finished explanations are saved, so opening the same paper again uses no quota. The page shows which model wrote each one.

## The dataset

[librarian-bots/arxiv-metadata-snapshot](https://huggingface.co/datasets/librarian-bots/arxiv-metadata-snapshot) on Hugging Face (CC0 licence). It has the title, abstract, authors, categories and dates for 3,224,635 papers, but not their full text.

**Why this one:** it covers every arXiv subject, is more recent than the other arXiv datasets I compared, and includes the arXiv ID, so the app can fetch a full paper when asked.

**Why 20,000 papers and not all of them:** the app stays small enough for free hosting. The sample has 2,500 papers per subject, picked at random from the two years to October 2026. Taking only the newest papers would have covered just a few days of computer science.

## Run it

Needs Python 3.11 and a free [Gemini API key](https://aistudio.google.com/apikey).

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Set the key as `GEMINI_API_KEY`, either in the environment or in `.streamlit/secrets.toml`. Search works without a key.

| Setting | Default | What it does |
|---|---|---|
| `GEMINI_MODELS` | the four above | Models to try, in order |
| `DAILY_LIMIT` | `100` | Most new explanations per day |

To rebuild the data, put the dataset's parquet files in `data/raw/`, then:

```bash
pip install -r requirements-dev.txt
python scripts/build_data.py
python scripts/build_index.py
python scripts/check_search.py
pytest
```

## Limits

- The sample is a snapshot, so papers after October 2026 are missing.
- By default an explanation uses the abstract only. Turn on "Use the full paper" for more detail.
- A checked quote proves the sentence is in the paper. It does not prove the explanation is right, so check the original before relying on it.

## Next steps

- Explain any paper from a pasted arXiv link
- Ask follow-up questions about a paper
- Refresh the papers automatically
