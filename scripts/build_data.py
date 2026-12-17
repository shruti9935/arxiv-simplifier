"""Step 1: turn the 3.2M-paper Hugging Face dataset into a small, balanced sample.

Reads  data/raw/*.parquet   (librarian-bots/arxiv-metadata-snapshot)
Writes data/papers.parquet  (about 2,500 papers for each of arXiv's 8 subjects)
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
RAW = (ROOT / "data" / "raw" / "*.parquet").as_posix()
OUT = (ROOT / "data" / "papers.parquet").as_posix()

PER_SUBJECT = 2500
YEARS = 2

# A paper's first category is its primary one, e.g. "cs.LG stat.ML" -> "cs".
# Everything that is not one of the seven named groups is a physics archive.
SQL = f"""
COPY (
  WITH base AS (
    SELECT
      id,
      trim(regexp_replace(title, '\\s+', ' ', 'g'))    AS title,
      trim(regexp_replace(abstract, '\\s+', ' ', 'g')) AS abstract,
      trim(regexp_replace(authors, '\\s+', ' ', 'g'))  AS authors,
      split_part(categories, ' ', 1)                   AS category,
      split_part(split_part(categories, ' ', 1), '.', 1) AS archive,
      -- update_date changes when an old paper is revised, so use version 1
      CAST(strptime(versions[1].created, '%a, %d %b %Y %H:%M:%S GMT') AS DATE) AS published,
      comments
    FROM read_parquet('{RAW}')
  ),
  labelled AS (
    SELECT *, CASE archive
      WHEN 'cs'    THEN 'Computer Science'
      WHEN 'math'  THEN 'Mathematics'
      WHEN 'stat'  THEN 'Statistics'
      WHEN 'eess'  THEN 'Electrical Engineering'
      WHEN 'q-bio' THEN 'Quantitative Biology'
      WHEN 'q-fin' THEN 'Quantitative Finance'
      WHEN 'econ'  THEN 'Economics'
      ELSE 'Physics' END AS subject
    FROM base
  ),
  recent AS (
    SELECT * FROM labelled
    WHERE published >= (SELECT max(published) FROM base) - INTERVAL {YEARS} YEAR
      AND length(abstract) >= 200
      AND NOT regexp_matches(lower(coalesce(comments, '') || ' ' || abstract), 'withdrawn')
  ),
  -- hash(id) gives a random-looking order that is the same on every run
  ranked AS (
    SELECT *, row_number() OVER (PARTITION BY subject ORDER BY md5(id)) AS rn FROM recent
  )
  SELECT id, title, abstract, authors, category, subject, published
  FROM ranked WHERE rn <= {PER_SUBJECT}
  ORDER BY subject, id
) TO '{OUT}' (FORMAT parquet, COMPRESSION zstd)
"""

if __name__ == "__main__":
    con = duckdb.connect()
    con.execute(SQL)
    papers = con.sql(f"SELECT * FROM '{OUT}'").df()
    print(papers.groupby("subject")["published"].agg(["count", "min", "max"]).to_string())
    print(f"{len(papers)} papers, {papers['id'].nunique()} unique ids")
