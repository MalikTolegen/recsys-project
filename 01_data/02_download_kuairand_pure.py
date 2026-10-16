"""Download and unpack KuaiRand-Pure (47 MB archive, CC-BY-SA-4.0).

Source: Zenodo record 10439422 (Gao et al., CIKM'22). The MD5 is the one published in the
KuaiRand README. KuaiRand-Pure holds the standard logs and the platform's *randomly exposed*
videos for ~27k users, Apr 8 - May 8, 2022.

KuaiRand-Harm, the version used by De Toni et al., is not downloaded here: it ships inside
their repository, see 03_get_authors_repos.py.

usage:
  python 01_data/02_download_kuairand_pure.py
  python 01_data/02_download_kuairand_pure.py --from-local PATH/KuaiRand-Pure.tar.gz
-> data/raw/kuairand-pure/KuaiRand-Pure/data/*.csv
"""
import argparse
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _download import download, link_or_copy  # noqa: E402

from tcrc.paths import KUAIRAND_PURE, RAW  # noqa: E402

URL = "https://zenodo.org/records/10439422/files/KuaiRand-Pure.tar.gz"
MD5 = "0820331067a3784d9691136f772b35a7"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-local", type=Path, help="an already-downloaded KuaiRand-Pure.tar.gz")
    args = ap.parse_args()
    archive = RAW / "kuairand-pure" / "KuaiRand-Pure.tar.gz"
    if args.from_local:
        link_or_copy(args.from_local, archive, MD5, "md5")
    else:
        download(URL, archive, MD5, "md5")
    if not (KUAIRAND_PURE / "log_random_4_22_to_5_08_pure.csv").exists():
        with tarfile.open(archive) as tar:
            tar.extractall(archive.parent, filter="data")
    print("KuaiRand-Pure ready:", sorted(p.name for p in KUAIRAND_PURE.glob("*.csv")))


if __name__ == "__main__":
    main()
