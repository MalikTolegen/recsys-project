"""Shift corrections under weekly (window-by-window) redeployment.

At the end of window t a threshold is chosen with data up to t and served on window t+1.
  crc        split CRC on window t (w = 1)
  tors_w*    TORS constant inflation of the empirical risk, w in {1.2, 2, 3}
  lagged     w estimated from past deployments: sum of realized risks / sum of calibration
             risks at the deployed thresholds over the last 4 labelled deployments (clip 0.5-5)
  recency    CRC pooled over windows t-3..t with weights 2^-(age) (non-exchangeable CRC)
  rrc        Rolling Risk Control (Feldman et al. 2023): after every served list,
             g <- g + eta (L - alpha) / alpha on the grid index; uses only served-list flags.
             eta tuned on the tuning windows (not evaluated)
  oracle     threshold chosen with the served window's own labels (utility ceiling)
Evaluation windows: Yambda served weeks 18-42 (tuning 14-17); KuaiRand served windows 2-7.

usage: python 03_temporal_drift/10_corrections.py
Writes 03_temporal_drift/outputs/corrections_{rows,summary}.csv
"""
import numpy as np
import pandas as pd

from tcrc.crc import crc_index
from tcrc.evaluate import WC, null_band, oracle_index
from tcrc.paths import OUT_TEMPORAL, PROCESSED

OUT = OUT_TEMPORAL
OUT.mkdir(parents=True, exist_ok=True)
RHOS = (0.25, 0.5, 0.75)
ETAS = (0.5, 1, 2, 5, 10, 20, 50)
GROUPS = ("0", "(0,0.3]", "(0.3,1]", ">1")


def lagged_weight(history, m=4):
    """history: list of (realized risk on t+1, calibration risk on t) at deployed thresholds."""
    h = history[-m:]
    num, den = sum(r for r, _ in h), sum(c for _, c in h)
    return float(np.clip(num / den, 0.5, 5.0)) if den > 0 else 1.0


def rrc_run(wc, windows, alpha, eta, g0, seed=0):
    """Rolling risk control over the lists of `windows` (in order; lists shuffled per window).
    Returns {window: (row indices, grid index used for each)}."""
    rng = np.random.default_rng(seed)
    G = wc.loss.shape[1]
    g = float(g0)
    out = {}
    for v in windows:
        idx = rng.permutation(np.nonzero(wc.rows(v))[0])
        used = np.empty(len(idx), dtype=int)
        for j, r in enumerate(idx):
            gi = int(round(g))
            used[j] = gi
            g = min(max(g + eta * (wc.loss[r, gi] - alpha) / alpha, 0.0), G - 1.0)
        out[v] = (idx, used)
    return out


def evaluate(wc, dataset, strategy, run, first_eval, tune_windows):
    wins = wc.windows
    base0 = wc.loss[wc.rows(wins[0]), 0].mean()
    rows = []
    for rho in RHOS:
        alpha = (1 - rho) * base0
        # plain CRC thresholds per window and their calibration risks (for lagged weights)
        g_crc = {t: crc_index(wc.loss[wc.rows(t)], alpha)[0] for t in wins}
        history = []
        # RRC: tune eta on the tuning windows, then run from the start
        g_start = g_crc[wins[0]]
        if tune_windows:
            def tune_err(eta):
                res = rrc_run(wc, tune_windows, alpha, eta, g_start, seed=1)
                risk = np.mean([wc.loss[i, u].mean() for i, u in res.values()])
                return abs(risk / alpha - 1) + (0.05 if risk > alpha else 0.0)
            eta = min(ETAS, key=tune_err)
        else:
            eta = 5.0
        rrc = rrc_run(wc, [w for w in wins if w > wins[0]], alpha, eta, g_start, seed=2)
        for t in wins[:-1]:
            v = t + 1
            if v not in wins:
                continue
            rv = wc.rows(v)
            lagged_w = lagged_weight(history)
            cal = {}
            cal["crc"] = g_crc[t]
            for w in (1.2, 2.0, 3.0):
                cal[f"tors_w{w:g}"] = crc_index(wc.loss[wc.rows(t)], alpha, weight=w)[0]
            cal["lagged"] = crc_index(wc.loss[wc.rows(t)], alpha, weight=lagged_w)[0]
            pool = np.isin(wc.win, [s for s in wins if t - 3 <= s <= t])
            ages = t - wc.win[pool]
            cal["recency"] = crc_index(wc.loss[pool], alpha, sample_weights=0.5 ** ages)[0]
            cal["oracle"] = oracle_index(wc.loss[rv], alpha)
            # record the labelled outcome of the plain deployment for future lagged weights
            history.append((wc.loss[rv, g_crc[t]].mean(), wc.loss[wc.rows(t), g_crc[t]].mean()))
            if v < first_eval:
                continue
            nb = null_band(wc.loss[rv], np.array([alpha]), reps=100, seed=int(v))
            for method, g in list(cal.items()) + [("rrc", None)]:
                if method == "rrc":
                    idx, used = rrc[v]
                    sel = np.zeros(len(wc.win), bool)
                    sel[idx] = True
                    order = np.argsort(idx)
                    m = wc.metrics(sel, used[order])
                    g_report = float(np.mean(used))
                    per_row = dict(zip(idx, used))
                else:
                    m = wc.metrics(rv, g)
                    g_report = g
                row = {"dataset": dataset, "strategy": strategy, "run": run, "rho": rho, "alpha": alpha,
                       "method": method, "window": int(v), "risk": m["loss"], "excess": m["loss"] / alpha - 1,
                       "null_hi": np.quantile(nb, 0.975), "ndcg": m["ndcg"], "recall": m["recall"],
                       "size": m["size"], "n_safe": m["n_safe"], "g": g_report,
                       "w_lagged": lagged_w if method == "lagged" else np.nan,
                       "eta": eta if method == "rrc" else np.nan}
                if wc.grp is not None:
                    for grp in GROUPS:
                        rg = np.nonzero(rv & (wc.grp == grp))[0]
                        if method == "rrc":
                            row[f"risk_{grp}"] = np.mean([wc.loss[r, per_row[r]] for r in rg])
                        else:
                            row[f"risk_{grp}"] = wc.loss[rg, g].mean()
                rows.append(row)
    return rows


def summarize(df):
    out = []
    for key, d in df.groupby(["dataset", "strategy", "rho", "method"]):
        out.append(dict(zip(["dataset", "strategy", "rho", "method"], key),
                        windows=len(d), mean_risk_over_alpha=(d.risk / d.alpha).mean(),
                        share_windows_above_alpha=(d.excess > 0).mean(),
                        share_windows_above_null=(d.excess > d.null_hi).mean(),
                        worst_excess=d.excess.max(), ndcg=d.ndcg.mean(), recall=d.recall.mean(),
                        n_safe=d.n_safe.mean(), size=d["size"].mean(),
                        w_lagged=d.w_lagged.mean(), eta=d.eta.mean()))
    return pd.DataFrame(out)


def main():
    rows = []
    for events in ("rec", "organic"):
        for strategy in ("remove", "replace"):
            path = PROCESSED / "yambda" / "curves" / f"{events}_{strategy}.npz"
            if path.exists():
                rows += evaluate(WC.load(path), f"yambda-{events}", strategy, 0, first_eval=18,
                                 tune_windows=[14, 15, 16, 17])
                print(f"yambda-{events} {strategy} done", flush=True)
    for run in range(10):
        for strategy in ("remove", "replace"):
            path = PROCESSED / "kuairand" / "curves" / f"run{run}_{strategy}.npz"
            if path.exists():
                rows += evaluate(WC.load(path), "kuairand", strategy, run, first_eval=2, tune_windows=[1])
        print(f"kuairand run {run} done", flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "corrections_rows.csv", index=False)
    s = summarize(df)
    s.to_csv(OUT / "corrections_summary.csv", index=False)
    print(s.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
