"""Loss curves and conformal risk control for risk-controlling recommenders.

Unit of calibration = one user's list in a window (as in the TORS code). For a threshold
grid lambda_1 < ... < lambda_G on the risk-control score s(u, i) (higher = safer; the filter
keeps s >= lambda), every list is turned once into curves over the grid:

  loss[g]    number of flagged items in the served top-k / k   (TORS Eq. 6, divided by k)
  size[g]    number of items served (<= k)
  ndcg[g]    nDCG@k, gains = relevance (e.g. played share), ideal list over all servable items
  recall[g]  hits / min(|relevant|, k), relevant = candidates with relevance >= user's 75th pct
  n_safe[g]  number of safe (replacement) items in the served list

Strategies
  remove   candidates with s >= lambda, top-k by the ranker (filter, then top-k; as TORS)
  replace  as remove, but every candidate removed by the filter frees a slot for the user's
           next-best safe item (previously consumed, unflagged); deterministic version of the
           TORS "hybrid" code, which picks replacements at random.

Calibration: split CRC (Angelopoulos et al.), optionally with the TORS inflation weight w, and
sample weights (non-exchangeable / recency weighting, Barber et al. 2023).
"""
from dataclasses import dataclass, field

import numpy as np

K = 20


@dataclass
class Curves:
    users: np.ndarray                  # (n,) user ids
    loss: np.ndarray                   # (n, G)
    size: np.ndarray
    ndcg: np.ndarray
    recall: np.ndarray
    n_safe: np.ndarray
    grid: np.ndarray                   # (G,) ascending thresholds
    meta: dict = field(default_factory=dict)

    def subset(self, mask):
        return Curves(self.users[mask], self.loss[mask], self.size[mask], self.ndcg[mask],
                      self.recall[mask], self.n_safe[mask], self.grid, dict(self.meta))

    @staticmethod
    def concat(parts):
        grid = parts[0].grid
        return Curves(*(np.concatenate([getattr(p, f) for p in parts]) for f in
                        ("users", "loss", "size", "ndcg", "recall", "n_safe")), grid)


def list_curves(rank, score, flag, rel, grid, k=K, safe_rank=None, safe_flag=None, safe_rel=None,
                refill=True):
    """Curves for one user. Candidate arrays are 1-D; safe arrays may be None (remove).

    refill=False ("no refill", R10): take the ranker's top k first, then drop the items below the
    threshold without moving lower-ranked candidates up. A stricter threshold can only drop items,
    so the loss is non-increasing in the threshold by construction (no monotonization needed);
    the price is shorter lists. nDCG keeps the same ideal (best k of all candidates).
    """
    order = np.argsort(-rank, kind="stable")
    rank, score, flag, rel = rank[order], score[order], flag[order], rel[order]
    kept = score[:, None] >= grid[None, :]                       # (n, G)
    n_cand = len(rank)
    if not refill:
        if safe_rank is not None and len(safe_rank):
            raise ValueError("refill=False is defined for the remove strategy only")
        kept = kept & (np.arange(n_cand) < k)[:, None]           # only the unfiltered top k can be served
    if safe_rank is not None and len(safe_rank):
        # Slot filling: m_g removed candidates -> the m_g highest-ranked safe items are available.
        s_order = np.argsort(-safe_rank, kind="stable")
        s_rank, s_flag, s_rel = safe_rank[s_order], safe_flag[s_order], safe_rel[s_order]
        removed = n_cand - kept.sum(0)                           # (G,)
        s_avail = np.arange(len(s_rank))[:, None] < removed[None, :]
        allr = np.concatenate([rank, s_rank])
        merge = np.argsort(-allr, kind="stable")
        avail = np.vstack([kept, s_avail])[merge]
        flags = np.concatenate([flag, s_flag])[merge].astype(float)
        rels = np.concatenate([rel, s_rel])[merge].astype(float)
        is_safe = np.concatenate([np.zeros(n_cand, bool), np.ones(len(s_rank), bool)])[merge]
        ideal_pool = np.concatenate([rel, s_rel])
    else:
        avail, flags, rels = kept, flag.astype(float), rel.astype(float)
        is_safe = np.zeros(n_cand, bool)
        ideal_pool = rel
    pos = np.cumsum(avail, axis=0)                               # position among available items
    top = avail & (pos <= k)
    loss = (flags[:, None] * top).sum(0) / k
    size = top.sum(0)
    with np.errstate(divide="ignore"):                          # pos = 0 cells are masked out
        disc = np.where(top, 1.0 / np.log2(pos + 1.0), 0.0)
    ideal = np.sort(ideal_pool.astype(float))[::-1][:k]
    idcg = (ideal / np.log2(np.arange(2, len(ideal) + 2))).sum()
    ndcg = (rels[:, None] * disc).sum(0) / idcg if idcg > 0 else np.zeros(len(grid))
    thr = np.percentile(rel, 75)
    relevant = np.zeros(len(rels), bool)
    relevant[~is_safe] = rels[~is_safe] >= thr
    n_rel = min(int((rel >= thr).sum()), k)
    recall = (top & relevant[:, None]).sum(0) / n_rel if n_rel > 0 else np.zeros(len(grid))
    n_safe = (top & is_safe[:, None]).sum(0)
    return loss, size, ndcg, recall, n_safe


def build_curves(df, grid, k=K, user="u", rank="rank", score="score", flag="flag", rel="rel",
                 safe=None, min_items=K, refill=True):
    """Curves for every user in `df` with at least `min_items` candidates.

    `safe`: optional DataFrame of replacement items with fixed columns [user, "rank", "flag",
    "rel"] (switches the strategy to replace). `refill=False`: see `list_curves`.
    """
    df = df.sort_values(user, kind="stable")
    uids, starts, counts = np.unique(df[user].to_numpy(), return_index=True, return_counts=True)
    cols = {c: df[c].to_numpy() for c in (rank, score, flag, rel)}
    safe_groups = {}
    if safe is not None and len(safe):
        s = safe.sort_values(user, kind="stable")
        su, ss, sc = np.unique(s[user].to_numpy(), return_index=True, return_counts=True)
        sarr = {c: s[c].to_numpy() for c in ("rank", "flag", "rel")}
        safe_groups = {u: (a, a + c) for u, a, c in zip(su, ss, sc)}
    out = {f: [] for f in ("loss", "size", "ndcg", "recall", "n_safe")}
    kept_users = []
    for u, a, c in zip(uids, starts, counts):
        if c < min_items:
            continue
        sl = slice(a, a + c)
        args = [cols[rank][sl], cols[score][sl], cols[flag][sl], cols[rel][sl], grid, k]
        if u in safe_groups:
            b, e = safe_groups[u]
            args += [sarr["rank"][b:e], sarr["flag"][b:e], sarr["rel"][b:e]]
        for f, v in zip(out, list_curves(*args, refill=refill)):
            out[f].append(v)
        kept_users.append(u)
    G = len(grid)
    arr = {f: np.array(v, dtype=float).reshape(-1, G) for f, v in out.items()}
    return Curves(np.array(kept_users), arr["loss"], arr["size"], arr["ndcg"], arr["recall"],
                  arr["n_safe"], np.asarray(grid))


def monotonize(loss):
    """max over larger thresholds: the smallest non-increasing upper envelope (CRC footnote)."""
    return np.maximum.accumulate(loss[:, ::-1], axis=1)[:, ::-1]


def crc_index(loss, alpha, B=1.0, weight=1.0, sample_weights=None, monotone=True):
    """Index of the calibrated threshold for each alpha (array in, array out).

    Split CRC: smallest lambda with  sum_i w_i L_i(lambda) / (W + 1) + B / (W + 1) <= alpha,
    W = sum_i w_i (w_i = 1: the usual n/(n+1) R_hat + B/(n+1)). `weight` multiplies the
    empirical risk as in the TORS code (w in {1, 1.2, 2, 3}).

    monotone
      True         monotonize every list's curve (CRC paper, Cor. 1): finite-sample guarantee
      "aggregate"  monotonize the adjusted mean risk instead (CRC paper, App. A): the first
                   threshold from which every larger one satisfies the bound; asymptotic
                   guarantee only
      False        first grid point satisfying the bound, exactly as the released code does
    Falls back to the largest threshold when no point satisfies the bound.
    """
    L = monotonize(loss) if monotone is True else loss
    w = np.ones(len(L)) if sample_weights is None else np.asarray(sample_weights, float)
    W = w.sum()
    adjusted = weight * (w @ L) / (W + 1.0) + B / (W + 1.0)
    if monotone == "aggregate":
        adjusted = np.maximum.accumulate(adjusted[::-1])[::-1]
    alpha = np.atleast_1d(alpha)
    ok = adjusted[None, :] <= alpha[:, None]
    idx = np.where(ok.any(1), ok.argmax(1), len(adjusted) - 1)
    return idx


def score_grid(scores, n=200):
    """Quantile grid on the score (plus -inf = no filtering and +inf = remove everything)."""
    q = np.unique(np.quantile(scores, np.linspace(0, 1, n)))
    return np.concatenate([[-np.inf], q, [np.inf]])


def crc_index_by_group(loss, groups, alpha, sample_weights=None, **kw):
    """One CRC threshold per group (CRC paper, Prop. 5): {group: grid index}, scalar alpha.

    Each group's threshold controls the expected risk within that group; the largest of them
    ("max") controls it in every group at once with a single threshold for everyone.
    """
    groups = np.asarray(groups)
    w = np.ones(len(loss)) if sample_weights is None else np.asarray(sample_weights, float)
    out = {}
    for g in np.unique(groups):
        m = groups == g
        out[g] = int(crc_index(loss[m], alpha, sample_weights=w[m], **kw)[0])
    out["max"] = max(out.values())
    return out


def bad_list_loss(loss, m, k=K):
    """Tail loss for R5: 1 where a list serves more than m flagged items (loss = flags / k), else 0.

    CRC on this loss controls the expected share of lists with more than m flagged items (CRC paper,
    Prop. 4 style: a quantile of the per-list loss instead of its mean). Values are 0/1, so B = 1.
    """
    return (np.rint(np.asarray(loss) * k) > m).astype(float)
