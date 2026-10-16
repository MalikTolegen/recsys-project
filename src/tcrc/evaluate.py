"""Shared evaluation utilities over precomputed per-(window, user) curves."""
from dataclasses import dataclass

import numpy as np

from tcrc.crc import crc_index, monotonize

FIELDS = ("loss", "size", "ndcg", "recall", "n_safe")


@dataclass
class WC:
    """All curves of one dataset/strategy: rows are (window, user) lists."""
    win: np.ndarray
    users: np.ndarray
    grid: np.ndarray
    loss: np.ndarray
    size: np.ndarray
    ndcg: np.ndarray
    recall: np.ndarray
    n_safe: np.ndarray
    grp: np.ndarray = None

    @staticmethod
    def load(path):
        z = np.load(path, allow_pickle=True)
        return WC(z["win"], z["users"], z["grid"], *(z[f] for f in FIELDS),
                  grp=z["grp"] if "grp" in z else None)

    @property
    def windows(self):
        return np.unique(self.win)

    def rows(self, w, mask=None):
        m = self.win == w
        return m if mask is None else m & mask

    def metrics(self, rows, g):
        """Mean metrics of the lists `rows` served at grid index g (scalar or per-row array)."""
        idx = np.nonzero(rows)[0]
        gg = np.broadcast_to(np.asarray(g), idx.shape) if np.ndim(g) == 0 else np.asarray(g)
        return {f: float(getattr(self, f)[idx, gg].mean()) for f in FIELDS}


def oracle_index(loss_rows, alpha):
    """Smallest threshold whose (monotonized) mean realized risk on these lists is <= alpha."""
    mean = monotonize(loss_rows.mean(0, keepdims=True))[0]
    ok = mean <= alpha
    return int(ok.argmax()) if ok.any() else len(mean) - 1


def null_band(loss_rows, alpha, reps=100, seed=0):
    """Exchangeable reference: calibrate on a random half of the lists, test on the other half.
    Returns the realized risk / alpha - 1 of each repetition."""
    rng = np.random.default_rng(seed)
    n = len(loss_rows)
    out = np.empty(reps)
    for r in range(reps):
        perm = rng.permutation(n)
        a, b = perm[: n // 2], perm[n // 2:]
        g = crc_index(loss_rows[a], alpha)[0]
        out[r] = loss_rows[b, g].mean() / alpha - 1
    return out
