"""Step 2: convert every title + abstract to numbers once, and save them."""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.search import PAPERS, VECTORS, embed, load_model

if __name__ == "__main__":
    papers = pd.read_parquet(PAPERS)
    texts = (papers["title"] + ". " + papers["abstract"]).tolist()
    start = time.time()
    vectors = embed(load_model(), texts)
    np.save(VECTORS, vectors.astype(np.float16))
    print(f"{vectors.shape[0]} papers x {vectors.shape[1]} numbers in {time.time() - start:.0f}s")
