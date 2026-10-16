"""Download Yambda-500m (flat format): listens and dislikes, ~3.7 GB in total.

Source: Hugging Face dataset yandex/yambda (Ploshkin et al., RecSys'25), files flat/500m/*.parquet.
Checksums are the SHA-256 values Hugging Face publishes for these files.

usage:
  python 01_data/01_download_yambda.py                      # download (resumable)
  python 01_data/01_download_yambda.py --from-local DIR     # reuse files you already have (hard link)
-> data/raw/yambda/flat/500m/{listens,dislikes}.parquet
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _download import download, link_or_copy  # noqa: E402

from tcrc.paths import YAMBDA_500M  # noqa: E402

BASE = "https://huggingface.co/datasets/yandex/yambda/resolve/main/flat/500m"
FILES = {
    "dislikes.parquet": "024315c47a5f8b5d5f51a51bc1ff384a770bec5b32f840349715003921f5d200",  # 9.99 MB
    "listens.parquet": "bb0a1f9606c33aacf93b0bd6d71fe79a9715d2514f624de9b3e6907f41deea67",   # 3.68 GB
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-local", type=Path, help="folder that already holds listens.parquet and dislikes.parquet")
    args = ap.parse_args()
    for name, sha in FILES.items():
        dest = YAMBDA_500M / name
        if args.from_local:
            link_or_copy(args.from_local / name, dest, sha)
        else:
            download(f"{BASE}/{name}", dest, sha)
    print(f"Yambda-500m ready in {YAMBDA_500M}")


if __name__ == "__main__":
    main()
