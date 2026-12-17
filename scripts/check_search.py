"""Run 20 everyday-language searches and show what comes back.

"Subject match" is a rough check: is a paper from the expected subject in the top 5?
Read the titles too, because a good paper can sit under a neighbouring subject.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.search import Index

QUERIES = [
    ("teaching computers to write code", "Computer Science"),
    ("chatbots that make things up", "Computer Science"),
    ("keeping personal data private when training AI", "Computer Science"),
    ("how black holes form", "Physics"),
    ("building better quantum computers", "Physics"),
    ("materials that conduct electricity with no loss", "Physics"),
    ("patterns in prime numbers", "Mathematics"),
    ("equations that describe flowing water", "Mathematics"),
    ("shapes and surfaces in higher dimensions", "Mathematics"),
    ("how sure can we be about cause and effect", "Statistics"),
    ("dealing with missing data in surveys", "Statistics"),
    ("removing background noise from speech", "Electrical Engineering"),
    ("keeping the power grid stable with solar energy", "Electrical Engineering"),
    ("how diseases spread through a population", "Quantitative Biology"),
    ("how brain cells work together", "Quantitative Biology"),
    ("predicting how proteins fold", "Quantitative Biology"),
    ("predicting stock crashes", "Quantitative Finance"),
    ("how to price options", "Quantitative Finance"),
    ("effect of minimum wage on jobs", "Economics"),
    ("how auctions should be designed", "Economics"),
]

if __name__ == "__main__":
    index = Index.load()
    index.search("warm up")
    hits, seconds = 0, []
    for query, expected in QUERIES:
        start = time.perf_counter()
        top = index.search(query, k=5)
        seconds.append(time.perf_counter() - start)
        hit = expected in set(top["subject"])
        hits += hit
        print(f"\n[{'ok' if hit else 'MISS'}] {query}  (expected {expected})")
        for _, row in top.head(3).iterrows():
            print(f"   {row['score']:.2f}  {row['subject']:<22} {row['title'][:90]}")
    print(f"\nSubject match in top 5: {hits}/{len(QUERIES)}")
    print(f"Average search time: {1000 * sum(seconds) / len(seconds):.0f} ms")
