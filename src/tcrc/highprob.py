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

from tcrc.crc import K, monotonize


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


def exceed_alarm(x, tau, delta):
    """Anytime-valid alarm for H: E[x] <= tau on a stream x_1, x_2, ... in [0, 1] (R8 monitoring).

    Capital K_t = prod_{s<=t} (1 + nu_s (x_s - tau)) with nu_s in [0, 1/(2 tau)] chosen from
    x_1..x_{s-1} only. Under H every factor has mean <= 1, so K is a nonnegative supermartingale
    and P(max_t K_t >= 1/delta) <= delta (Ville): checking after every list, or after every week,
    raises a false alarm with probability at most delta over the whole stream.
    nu_s is the predictable plug-in bet of Waudby-Smith & Ramdas (2024); it does not depend on the
    stream's length, so appending a new week continues the same test.

    Returns (alarm: bool, index of the first list at which the alarm fires or -1, log max capital).
    """
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return False, -1, 0.0
    t = np.arange(1, n + 1)
    muhat = (np.cumsum(x) + 0.5) / (1 + t)
    s2 = (np.cumsum((x - muhat) ** 2) + 0.25) / (1 + t)
    s2 = np.concatenate([[0.25], s2[:-1]])                                # predictable
    nu = np.sqrt(2 * np.log(1 / delta) / (s2 * t * np.log1p(t)))
    nu = np.minimum(nu, 0.5 / max(tau, 1e-12))
    log_k = np.cumsum(np.log1p(nu * (x - tau)))
    hit = np.nonzero(log_k >= np.log(1 / delta))[0]
    return bool(len(hit)), int(hit[0]) if len(hit) else -1, float(log_k.max())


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


TARGET_RISES = (1.1, 1.25, 1.5, 2.0)


class RiskDetector:
    """Change detector for H: risk <= tau, updated once per served week (R8 risk alarm).

    A Shiryaev-Roberts e-detector (Shin, Ramdas & Rinaldo, 2024) with one candidate start per week.
    For a bet nu the week's factor is
        E_w = prod_{lists i of week w} (1 + nu (x_i - tau)),
    which has mean <= 1 under H, and the statistic follows R_w = (R_{w-1} + 1) E_w, R_0 = 0.
    R_w sums the capital of bets started at the beginning of every week so far, so old safe weeks
    do not dilute a recent rise: a bet started after the change grows on its own.

    Bet size. A list's loss is (flagged items) / k, so E[x^2] ~ E[x] / k when harm is rare, and the
    growth-optimal bet against a risk of m * tau is about nu = k (1 - 1/m). We average the statistic
    over m in TARGET_RISES (a mixture, so no single rise has to be guessed); nu is capped at
    0.5 / tau so every factor stays positive.

    Guarantee: R_k + (n - k) is a nonnegative supermartingale under H, so by Ville's inequality
    P(an alarm within n weeks) <= n / A. With A = horizon / delta, the chance of any false alarm
    over a deployment of `horizon` weeks is at most delta. Losses must lie in [0, 1].
    """

    def __init__(self, tau, horizon, delta=0.1, rises=TARGET_RISES, k=K):
        self.tau = float(tau)
        m = np.asarray(rises, float)
        self.nu = np.minimum(k * (1 - 1 / m), 0.5 / max(self.tau, 1e-12))
        self.log_a = np.log(horizon / delta)
        self.log_r = np.full(len(m), -np.inf)

    def update(self, x):
        """Add one week of losses; return True if the alarm fires."""
        x = np.asarray(x, float)
        log_e = np.log1p(self.nu[:, None] * (x[None, :] - self.tau)).sum(1)
        self.log_r = np.logaddexp(self.log_r, 0.0) + log_e
        return self.stat >= self.log_a

    @property
    def stat(self):
        """log of the mixture statistic, compared with log(horizon / delta)."""
        return float(np.logaddexp.reduce(self.log_r) - np.log(len(self.log_r)))
