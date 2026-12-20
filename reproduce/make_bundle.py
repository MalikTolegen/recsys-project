"""Pack the per-list curves behind the headline results into one small file for reproduce.py.

One row per (week, user) list of recommended traffic on Yambda and one column per filter threshold:
number of flagged items (0-20) and nDCG@20, with and without refilling the list. User ids are left out.

usage: python reproduce/make_bundle.py   (after 03_temporal_drift/08 and 04_research/r10_no_refill/01)
Writes reproduce/yambda_rec_curves.npz
"""
from pathlib import Path

import numpy as np

from tcrc.evaluate import WC
from tcrc.paths import PROCESSED

K = 20
CURVES = PROCESSED / "yambda" / "curves"


def main():
    out = {}
    for rule, name in (("refill", "rec_remove"), ("norefill", "rec_norefill")):
        wc = WC.load(CURVES / f"{name}.npz")
        flagged = np.rint(wc.loss * K).astype(np.uint8)
        assert np.allclose(flagged / K, wc.loss, atol=1e-12), "loss must be a multiple of 1/20"
        out["week"] = wc.win.astype(np.uint8)
        out[f"{rule}_flagged"] = flagged
        out[f"{rule}_ndcg"] = wc.ndcg.astype(np.float32)
    path = Path(__file__).resolve().parent / "yambda_rec_curves.npz"
    np.savez_compressed(path, **out)
    print(f"{path.name}: {path.stat().st_size / 1e6:.1f} MB, {len(out['week'])} lists")


if __name__ == "__main__":
    main()
