# Yambda-500m: quick EDA

Source files: `listens.parquet` (3.68 GB), `dislikes.parquet` (10.0 MB).

## `listens`: 466,512,103 rows, 6 columns

| column | type | nulls | example | meaning |
|---|---|---|---|---|
| uid | UINTEGER | 0 | 10 | user id |
| timestamp | UINTEGER | 0 | 3848010 | seconds since the start of the log, binned to 5 s |
| item_id | UINTEGER | 0 | 6490652 | track id |
| is_organic | UTINYINT | 0 | 0 | 1 = organic (user-initiated), 0 = recommendation-driven |
| played_ratio_pct | USMALLINT | 0 | 100 | share of the track that was played, in % |
| track_length_seconds | UINTEGER | 0 | 115 | track duration in seconds |

## `dislikes`: 1,128,113 rows, 4 columns

| column | type | nulls | example | meaning |
|---|---|---|---|---|
| uid | UINTEGER | 0 | 10 | user id |
| timestamp | UINTEGER | 0 | 19324660 | seconds since the start of the log, binned to 5 s |
| item_id | UINTEGER | 0 | 8989831 | track id |
| is_organic | UTINYINT | 0 | 1 | 1 = organic (user-initiated), 0 = recommendation-driven |

## Overall

| table | rows | users | items | span_days | span_weeks | organic_share |
|---|---|---|---|---|---|---|
| listens | 466,512,103 | 92,085 | 2,796,658 | 300.9 | 42.99 | 0.5139 |
| dislikes | 1,128,113 | 59,381 | 232,382 | 300.9 | 42.99 | 0.5269 |

Distinct users with any event: **98,824**. Dislikes per listen: **0.2418%**.

## Distributions

| quantity | count | mean | std | min | p25 | median | p75 | p90 | p99 | max |
|---|---|---|---|---|---|---|---|---|---|---|
| listens per user | 92,085 | 5,066.1 | 5,480.5 | 1 | 996 | 3,075 | 7,279 | 13,015.6 | 23,817.0 | 27,730 |
| distinct tracks listened per user | 92,085 | 1,457.8 | 1,304.9 | 1 | 493 | 1,117 | 2,052 | 3,190 | 5,901 | 14,541 |
| dislikes per user (all users) | 98,824 | 11.42 | 87.56 | 0 | 0 | 1 | 5 | 17 | 160 | 7,939 |
| dislikes per user (users with >= 1) | 59,381 | 19 | 112.3 | 1 | 2 | 4 | 10 | 29 | 247 | 7,939 |
| dislikes / distinct tracks per user (users with listens) | 92,085 | 0.006073 | 0.03148 | 0 | 0 | 0.0007413 | 0.003577 | 0.01117 | 0.08907 | 2.896 |
| listens per track | 2,796,658 | 166.8 | 2,182.6 | 1 | 1 | 3 | 13 | 79 | 2,855 | 445,198 |
| dislikes per track (tracks with >= 1) | 232,382 | 4.855 | 17.38 | 1 | 1 | 1 | 3 | 9 | 62 | 1,630 |
| played_ratio_pct per listen | 466,512,103 | 64.65 | 44.11 | 0 | 7 | 100 | 100 | 100 | 100 | 159 |
| track_length_seconds per listen | 466,512,103 | 207.3 | 86.09 | 5 | 165 | 200 | 235 | 275 | 435 | 2,495 |

Users with at least one dislike: **60.1%**.

## Weekly volumes (first and last 3 weeks; full table in `eda_yambda_weekly.csv`)

| week | listens | dislikes | active_users | organic_share | dislikes_per_listen |
|---|---|---|---|---|---|
| 0 | 7,572,876 | 19,335 | 42,047 | 0.4884 | 0.002553 |
| 1 | 7,827,772 | 20,020 | 42,936 | 0.4875 | 0.002558 |
| 2 | 8,000,856 | 21,432 | 43,626 | 0.4893 | 0.002679 |
| 40 | 15,021,436 | 34,847 | 75,879 | 0.5204 | 0.00232 |
| 41 | 14,970,582 | 33,044 | 81,893 | 0.5239 | 0.002207 |
| 42 | 14,384,651 | 31,985 | 80,019 | 0.5111 | 0.002224 |

## Figures

![weekly](fig_eda_yambda_weekly.png)

![per user](fig_eda_yambda_per_user.png)
