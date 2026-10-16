"""KuaiRand-Harm (RecSys'25 preprocessing) in the same per-pair schema as Yambda.

The source CSV has one row per (user, video): first exposure with its timestamp, plus the
outcome of the second exposure (is_hate_y, fraction_play_time_y) but not its time, so
t2 is null. Times are seconds since 2022-04-07 00:00 Beijing time (UTC+8; the log starts
that afternoon, so day 0 is partial and the documented Apr 8 - May 8 span is days 1-31), so day
windows follow the local calendar. Played shares are kept as fractions (can exceed 1).

Output: data/processed/kuairand/pairs.parquet
"""
import pandas as pd

from tcrc.paths import KUAIRAND_HARM_CSV, PROCESSED

ORIGIN = pd.Timestamp("2022-04-07 00:00:00", tz="Asia/Shanghai")


def main():
    cols = ["user_id", "video_id", "is_hate", "timestamp", "fraction_play_time", "duration_ms",
            "is_rand", "is_hate_y", "fraction_play_time_y"]
    df = pd.read_csv(KUAIRAND_HARM_CSV, compression="gzip", usecols=cols)
    ts = pd.to_datetime(df["timestamp"], format="ISO8601").dt.tz_convert("Asia/Shanghai")
    repeated = df["is_hate_y"].notna()
    out = pd.DataFrame({
        "uid": df["user_id"].astype("uint32"),
        "item_id": df["video_id"].astype("uint32"),
        "n_exp": (1 + repeated).astype("uint32"),  # 2 means "seen at least twice"
        "len_s": df["duration_ms"] / 1000.0,
        "t1": (ts - ORIGIN).dt.total_seconds(),
        "played1": df["fraction_play_time"],
        "is_rand1": df["is_rand"].astype(bool),
        "flag1": df["is_hate"].astype(bool),
        "t2": float("nan"),
        "played2": df["fraction_play_time_y"],
        "flag2": df["is_hate_y"].astype("boolean"),
    })
    out["flag_any"] = out["flag1"] | out["flag2"].fillna(False)
    dest = PROCESSED / "kuairand"
    dest.mkdir(parents=True, exist_ok=True)
    out.to_parquet(dest / "pairs.parquet", index=False)
    print(f"{len(out):,} pairs | {out.uid.nunique():,} users | {out.item_id.nunique():,} items | "
          f"{int(out.flag1.sum()):,} first-exposure flags | {int(repeated.sum()):,} repeated | "
          f"days {out.t1.min() / 86400:.2f} .. {out.t1.max() / 86400:.2f}")


if __name__ == "__main__":
    main()
