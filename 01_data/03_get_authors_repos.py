"""Clone the original authors' repositories at the exact commits this project was verified against.

  mitigating-harm-recsys               De Toni et al., RecSys'25. Contains the KuaiRand-Harm dataset,
                                       the precomputed model scores and the experiment code (02_*).
  risk-controlling-recommender-systems De Toni et al., TORS'26. Model classes (NCF, LightGCL) reused
                                       by 03_temporal_drift/07_train_models.py.
  collective-action-recsys (optional)  De Toni et al., 2026 follow-up with per-user thresholds.

usage:
  python 01_data/03_get_authors_repos.py                    # clone from GitHub
  python 01_data/03_get_authors_repos.py --from-local DIR   # clone from local copies in DIR (no network)
  python 01_data/03_get_authors_repos.py --with-collective
-> external/<repo>/
"""
import argparse
import subprocess
from pathlib import Path

from tcrc.paths import EXTERNAL

REPOS = {
    "mitigating-harm-recsys": ("https://github.com/geektoni/mitigating-harm-recsys.git",
                               "f4dfa8a727d560cd6c7c0d99a981bff690ee6b7a"),
    "risk-controlling-recommender-systems": ("https://github.com/geektoni/risk-controlling-recommender-systems.git",
                                             "81373d38375373192aed52a5ad28e63dae3f4a00"),
}
OPTIONAL = {
    "collective-action-recsys": ("https://github.com/geektoni/collective-action-recsys.git",
                                 "b7d22891a18fa2bc1e9d7c046beb62a1d4eadcaa"),
}


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True)


def get(name, url, commit, local_dir=None):
    dest = EXTERNAL / name
    if not dest.exists():
        source = str(local_dir / name) if local_dir else url
        git("-c", "core.longpaths=true", "clone", source, str(dest))
        if local_dir:
            git("remote", "set-url", "origin", url, cwd=dest)
    # Long file names inside these repos exceed Windows' 260-character limit otherwise.
    git("config", "core.longpaths", "true", cwd=dest)
    git("checkout", "--quiet", commit, cwd=dest)
    print(f"[ok] {name} @ {commit[:10]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-local", type=Path, help="folder that contains local clones of the repositories")
    ap.add_argument("--with-collective", action="store_true", help="also clone the 2026 per-user follow-up")
    args = ap.parse_args()
    EXTERNAL.mkdir(parents=True, exist_ok=True)
    repos = dict(REPOS, **(OPTIONAL if args.with_collective else {}))
    for name, (url, commit) in repos.items():
        get(name, url, commit, args.from_local)


if __name__ == "__main__":
    main()
