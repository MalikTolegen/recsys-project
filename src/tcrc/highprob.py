"""High-probability risk control: P(risk of the chosen threshold > alpha) <= delta.

Learn-then-Test (Angelopoulos et al., 2021) with fixed-sequence testing. For every grid index g,
test H_g: R(g) >= alpha with a betting test (Waudby-Smith & Ramdas, 2024; the WSR bound of
Bates et al.'s RCPS). Test from the strictest threshold (largest g) downward and stop at the
first H_g that is not rejected. With probability >= 1 - delta, every rejected threshold has
risk < alpha, whether or not the loss is monotone in the threshold.

Losses must lie in [0, 1]. The betting test adapts to the variance, which matters when the loss
is almost always 0 (rare harm).
"""
import numpy as np

from tcrc.crc import monotonize


def wsr_reject(x, alpha, delta):
    """Betting test of H: E[x] >= alpha for every column of x (n, G), rows in random order.

    Capital K_t = prod_{s<=t} (1 - nu_s (x_s - alpha)) is a nonnegative supermartingale under H,
    so rejecting when max_t K_t >= 1/delta has level delta (Ville). nu_s uses only x_1..x_{s-1}.
    """
    x = np.asarray(x, float)
    n = len(x)
    t = np.arange(1, n + 1)[:, None]
    muhat = (np.cumsum(x, 0) + 0.5) / (1 + t)
    s2 = (np.cumsum((x - muhat) ** 2, 0) + 0.25) / (1 + t)
    s2 = np.vstack([np.full((1, x.shape[1]), 0.25), s2[:-1]])          # predictable
    nu = np.minimum(np.sqrt(2 * np.log(1 / delta) / (n * s2)), 1.0)
    log_k = np.cumsum(np.log1p(-nu * (x - alpha)), 0)
    return log_k.max(0) >= np.log(1 / delta)


def ltt_index(loss, alpha, delta=0.1, monotone=False, seed=0):
    """Grid index chosen by fixed-sequence Learn-then-Test (scalar alpha).

    monotone=True runs it on per-list monotonized losses (then it is RCPS with the WSR bound).
    Falls back to the strictest threshold when even that one is not certified.
    """
    L = monotonize(loss) if monotone else np.asarray(loss, float)
    L = L[np.random.default_rng(seed).permutation(len(L))]
    rej = wsr_reject(L, alpha, delta)
    bad = np.nonzero(~rej)[0]
    g = bad.max() + 1 if len(bad) else 0
    return int(min(g, L.shape[1] - 1))
