"""Rebuild the authors' 10 KuaiRand-Harm splits (train / test+calibration), exactly as released.

The split files are not in the authors' repository; their own `train_rec.py --build-only-dataset`
regenerates them (random 70/30 split stratified on the flag, seed = run id). We then check that
every regenerated test+calibration pair has a precomputed score, i.e. that the splits match the
ones the authors used.

usage: python 01_data/04_build_kuairand_harm_splits.py      (needs 03_get_authors_repos.py first)
-> external/mitigating-harm-recsys/methods/kuairand/training/{train,test_calibration}_<run>_False_0.3.txt
"""
import subprocess
import sys

import pandas as pd

from tcrc.kuairand import COLS, load_scores
from tcrc.paths import HARM_REPO, KUAIRAND_SPLITS

RUNS = 10


def main():
    have = all((KUAIRAND_SPLITS / f"test_calibration_{r}_False_0.3.txt").exists() for r in range(RUNS))
    if not have:
        subprocess.run([sys.executable, "train_rec.py", "--runs", str(RUNS), "--build-only-dataset"],
                       cwd=HARM_REPO / "methods", check=True)
    for run in range(RUNS):
        temp = pd.read_table(KUAIRAND_SPLITS / f"test_calibration_{run}_False_0.3.txt", header=None, sep=" ",
                             names=COLS)
        scored = load_scores(run, "lightgcl")
        pairs = set(zip(temp.u, temp.item))
        match = pairs == set(zip(scored.u, scored.item))
        print(f"run {run}: {len(temp):,} test+calibration pairs, identical to the scored pairs: {match}")
        assert match, "regenerated split differs from the authors' scored pairs"


if __name__ == "__main__":
    main()
