"""Small download helpers shared by the 01_data scripts (resumable HTTP, checksums, local links)."""
import hashlib
import os
import shutil
from pathlib import Path

import requests
from tqdm import tqdm


def file_hash(path, algo="sha256", chunk=1 << 24):
    h = hashlib.new(algo)
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def download(url, dest, expected=None, algo="sha256"):
    """Download `url` to `dest`, resuming a partial file, then verify the checksum if given."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and expected and file_hash(dest, algo) == expected:
        print(f"[ok] {dest.name} already present and verified")
        return dest
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.exists() else 0
    headers = {"Range": f"bytes={have}-"} if have else {}
    with requests.get(url, stream=True, headers=headers, timeout=60, allow_redirects=True) as r:
        if r.status_code == 416:            # already complete
            pass
        else:
            r.raise_for_status()
            if have and r.status_code != 206:   # server ignored the range: restart
                have = 0
            total = int(r.headers.get("content-length", 0)) + have
            with open(part, "ab" if have else "wb") as f, tqdm(total=total, initial=have, unit="B",
                                                               unit_scale=True, desc=dest.name) as bar:
                for block in r.iter_content(1 << 20):
                    f.write(block)
                    bar.update(len(block))
    os.replace(part, dest)
    verify(dest, expected, algo)
    return dest


def link_or_copy(src, dest, expected=None, algo="sha256"):
    """Use an already-downloaded file: hard link (no extra disk space), else copy."""
    src, dest = Path(src), Path(dest)
    if not src.exists():
        raise FileNotFoundError(src)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        try:
            os.link(src, dest)
            print(f"[link] {dest}")
        except OSError:
            shutil.copy2(src, dest)
            print(f"[copy] {dest}")
    verify(dest, expected, algo)
    return dest


def verify(path, expected, algo="sha256"):
    if not expected:
        return
    got = file_hash(path, algo)
    if got != expected:
        raise RuntimeError(f"{algo} mismatch for {path}: expected {expected}, got {got}")
    print(f"[ok] {Path(path).name}: {algo} verified")
