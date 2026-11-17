"""Unit tests for the shared CRC code (src/tcrc). Fast: no datasets needed.

run: pytest -q
"""
import numpy as np
import pandas as pd

from tcrc.crc import K, build_curves, crc_index, list_curves, monotonize
from tcrc.paths import ROOT


def test_root_is_repository():
    assert (ROOT / "pyproject.toml").exists()


def test_remove_loss_matches_brute_force():
    rng = np.random.default_rng(0)
    for _ in range(50):
        n = rng.integers(5, 40)
        rank, score = rng.random(n), np.round(rng.normal(size=n), 1)
        flag, rel = (rng.random(n) < 0.3).astype(float), rng.random(n)
        grid = np.array([-np.inf, -0.5, 0.0, 0.5, np.inf])
        loss, size, *_ = list_curves(rank, score, flag, rel, grid)
        order = np.argsort(-rank, kind="stable")
        for g, lam in enumerate(grid):
            served = [j for j in order if score[j] >= lam][:K]          # filter, then top-k by ranker
            assert np.isclose(loss[g], flag[served].sum() / K)
            assert size[g] == len(served)


def test_no_refill_matches_brute_force_and_is_monotone():
    """R10: top k by the ranker first, then filter without refilling; the loss never rises."""
    rng = np.random.default_rng(3)
    for _ in range(50):
        n = rng.integers(5, 40)
        rank, score = rng.random(n), np.round(rng.normal(size=n), 1)
        flag, rel = (rng.random(n) < 0.3).astype(float), rng.random(n)
        grid = np.array([-np.inf, -0.5, 0.0, 0.5, np.inf])
        loss, size, ndcg, *_ = list_curves(rank, score, flag, rel, grid, refill=False)
        top = np.argsort(-rank, kind="stable")[:K]
        for g, lam in enumerate(grid):
            served = [j for j in top if score[j] >= lam]                # top-k by ranker, then filter
            assert np.isclose(loss[g], flag[served].sum() / K)
            assert size[g] == len(served)
        assert (np.diff(loss) <= 1e-15).all()
        assert np.allclose(loss, monotonize(loss[None])[0])


def test_monotonize_is_smallest_non_increasing_envelope():
    rng = np.random.default_rng(1)
    L = rng.random((30, 12))
    M = monotonize(L)
    assert (M >= L).all()
    assert (np.diff(M, axis=1) <= 1e-15).all()
    assert np.allclose(M[:, -1], L[:, -1])


def test_crc_index_picks_first_threshold_meeting_the_bound():
    rng = np.random.default_rng(2)
    L = monotonize(rng.random((200, 25)) * np.linspace(0.3, 0, 25))
    n = len(L)
    for alpha in (0.02, 0.05, 0.1):
        g = crc_index(L, alpha)[0]
        bound = n / (n + 1) * L.mean(0) + 1 / (n + 1)
        assert bound[g] <= alpha
        assert g == 0 or bound[g - 1] > alpha
    assert crc_index(L, -1.0)[0] == L.shape[1] - 1                  # infeasible: largest threshold


def test_crc_controls_expected_risk_on_exchangeable_data():
    """Calibrate on n lists, test on fresh lists from the same distribution: E[risk] <= alpha."""
    rng = np.random.default_rng(3)
    grid = np.concatenate([[-np.inf], np.linspace(-2, 2, 41), [np.inf]])
    alpha, risks = 0.05, []

    def draw(n_users):
        rows = []
        for u in range(n_users):
            z = rng.normal(size=K)                                   # item risk
            rows.append(pd.DataFrame({"u": u, "rank": rng.random(K), "score": -z + 0.5 * rng.normal(size=K),
                                      "flag": (rng.random(K) < 1 / (1 + np.exp(-(z - 2)))).astype(float),
                                      "rel": rng.random(K)}))
        return build_curves(pd.concat(rows), grid)

    for _ in range(40):
        cal, test = draw(150), draw(150)
        g = crc_index(cal.loss, alpha)[0]
        risks.append(test.loss[:, g].mean())
    risks = np.array(risks)
    assert risks.mean() <= alpha + 3 * risks.std() / np.sqrt(len(risks))


def test_weighted_crc_matches_nonexchangeable_crc():
    """crc_index with sample weights is the rule of Farinhas et al. (ICLR 2024), written literally:
    lambda_hat = inf{lambda : N_w / (N_w + 1) * R_w(lambda) + B / (N_w + 1) <= alpha},
    R_w = sum_i w_i L_i / N_w. Zero weights must equal dropping those lists."""
    rng = np.random.default_rng(4)
    L = monotonize(rng.random((300, 30)) * np.linspace(0.2, 0, 30))
    w = 0.5 ** rng.integers(0, 4, len(L))                             # recency weights in [0, 1]
    Nw = w.sum()
    for alpha in (0.01, 0.03, 0.08):
        bound = Nw / (Nw + 1) * (w @ L / Nw) + 1 / (Nw + 1)
        expected = int(np.nonzero(bound <= alpha)[0][0])
        assert crc_index(L, alpha, sample_weights=w)[0] == expected
    keep = rng.random(len(L)) < 0.5
    for alpha in (0.02, 0.05):
        assert crc_index(L, alpha, sample_weights=keep.astype(float))[0] == crc_index(L[keep], alpha)[0]


def test_aggregate_monotonization_scans_from_the_top():
    """monotone="aggregate": the first threshold from which the adjusted mean risk stays <= alpha."""
    rng = np.random.default_rng(5)
    L = rng.random((100, 40)) * 0.1                                  # non-monotone curves
    n = len(L)
    adj = n / (n + 1) * L.mean(0) + 1 / (n + 1)
    for alpha in np.quantile(adj, [0.2, 0.5, 0.8]):
        g = crc_index(L, alpha, monotone="aggregate")[0]
        assert (adj[g:] <= alpha).all() and (g == 0 or adj[g - 1] > alpha)
        assert g >= crc_index(L, alpha, monotone=False)[0]           # never below the raw rule
        assert g <= crc_index(L, alpha, monotone=True)[0]            # never above per-list
    M = monotonize(L)
    assert crc_index(M, 0.05, monotone="aggregate")[0] == crc_index(M, 0.05)[0]   # equal on monotone curves


def test_ltt_controls_risk_with_high_probability():
    """Rare, non-monotone losses: P(risk of the chosen threshold > alpha) <= delta."""
    from tcrc.highprob import ltt_index

    rng = np.random.default_rng(6)
    G, n, alpha, delta = 15, 800, 0.03, 0.1
    p = np.linspace(0.08, 0.0, G) + 0.01 * np.sin(np.arange(G))       # true risk, non-monotone
    p = np.clip(p, 0, 1)
    misses = 0
    for rep in range(200):
        L = (rng.random((n, G)) < p).astype(float)
        g = ltt_index(L, alpha, delta, seed=rep)
        misses += p[g] > alpha
    assert misses / 200 <= delta + 0.05
    assert ltt_index(np.zeros((n, G)), alpha, delta) == 0                # zero loss: no filtering


def test_exceed_alarm_false_alarm_rate_and_power():
    """Rare-harm losses (k = 20 items, p per item): few false alarms at tau = mean, fast detection above."""
    from tcrc.highprob import exceed_alarm

    rng = np.random.default_rng(7)
    p, delta = 0.004, 0.1
    tau = p                                                         # E[loss] = p under H
    false = [exceed_alarm(rng.binomial(K, p, 3000) / K, tau, delta)[0] for _ in range(200)]
    assert np.mean(false) <= delta + 0.05
    fired = [exceed_alarm(rng.binomial(K, 2 * p, 3000) / K, tau, delta)[0] for _ in range(50)]
    assert np.mean(fired) >= 0.9
    # appending data continues the same test: the first alarm index does not move
    x = rng.binomial(K, 2 * p, 3000) / K
    a1 = exceed_alarm(x, tau, delta)
    a2 = exceed_alarm(np.concatenate([x, rng.binomial(K, p, 2000) / K]), tau, delta)
    assert a1[0] and a2[1] == a1[1]


def test_risk_detector_false_alarms_and_late_change():
    """Week-level e-detector: rare false alarms under H, and it catches a rise after many safe weeks."""
    from tcrc.highprob import RiskDetector

    rng = np.random.default_rng(11)
    p, n, weeks, delta = 0.003, 2500, 25, 0.1
    false = 0
    for _ in range(100):
        det = RiskDetector(p, horizon=weeks, delta=delta)
        false += any(det.update(rng.binomial(K, p, n) / K) for _ in range(weeks))
    assert false / 100 <= delta + 0.05
    caught = []
    for _ in range(30):                       # 18 safe weeks at 0.8 tau, then 1.3 tau
        det = RiskDetector(p, horizon=weeks, delta=delta)
        path = [0.8] * 18 + [1.3] * 7
        hits = [det.update(rng.binomial(K, m * p, n) / K) for m in path]
        caught.append(next((w for w, h in enumerate(hits) if h), None))
    assert all(c is not None and 18 <= c <= 20 for c in caught)     # within 3 weeks of the change
    for tau in (0.001, 0.005):                                          # works at any alpha scale
        det = RiskDetector(tau, horizon=weeks, delta=delta)
        assert not any(det.update(rng.binomial(K, tau, n) / K) for _ in range(weeks))


def test_crc_index_by_group_matches_per_group_crc():
    from tcrc.crc import crc_index_by_group

    rng = np.random.default_rng(13)
    L = monotonize(rng.random((300, 20)) * np.linspace(0.3, 0, 20))
    grp = rng.choice(np.array(["a", "b", "c"]), 300)
    L[grp == "c"] *= 3                                   # one riskier group
    w = rng.random(300)
    out = crc_index_by_group(L, grp, 0.05, sample_weights=w)
    for g in ("a", "b", "c"):
        m = grp == g
        assert out[g] == crc_index(L[m], 0.05, sample_weights=w[m])[0]
    assert out["max"] == max(out["a"], out["b"], out["c"]) == out["c"]


def test_bad_list_loss_counts_lists_above_m():
    from tcrc.crc import bad_list_loss

    L = np.array([[0, 1, 2, 3], [5, 0, 0, 1]]) / K                 # flagged items per list and threshold
    assert (bad_list_loss(L, 0) == (L > 0)).all()
    assert (bad_list_loss(L, 1) == np.array([[0, 0, 1, 1], [1, 0, 0, 0]])).all()
    # CRC on the tail loss keeps the share of bad lists below beta on exchangeable draws
    rng = np.random.default_rng(14)
    grid_n = 12
    shares = []
    for _ in range(200):
        cal = rng.binomial(K, np.linspace(0.06, 0.0, grid_n), (400, grid_n)) / K
        new = rng.binomial(K, np.linspace(0.06, 0.0, grid_n), (400, grid_n)) / K
        g = crc_index(bad_list_loss(cal, 1), 0.10)[0]
        shares.append(bad_list_loss(new, 1)[:, g].mean())
    assert np.mean(shares) <= 0.10
