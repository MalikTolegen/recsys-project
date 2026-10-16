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
