# 04_research: follow-up experiments

Each folder answers one question about the results of `03_temporal_drift/` and has its own README (question,
how to run, results) and `outputs/`. Run `03_temporal_drift/run_all.sh` first. [`FINDINGS.md`](FINDINGS.md)
lists all results as F1, F2, ... with the files that back them. R3 and R7 were side experiments that are not
part of the report, so their numbers are missing here.

| Folder | Question |
|---|---|
| [`r1_nonexchangeable_crc`](r1_nonexchangeable_crc/) | What does the theory of non-exchangeable CRC say about recency weights, and which weights work best? |
| [`r2_conservativeness`](r2_conservativeness/) | Why is the realized risk so far below α? |
| [`r4_group_guarantees`](r4_group_guarantees/) | Does the promise hold for every group of users? |
| [`r5_tail_guarantees`](r5_tail_guarantees/) | What does it cost to promise the share of bad lists instead of the mean risk? |
| [`r6_high_probability`](r6_high_probability/) | Can the filter promise each single week, not only the average? |
| [`r8_alarm`](r8_alarm/) | How often should the filter be recalibrated, and do alarms help? |
| [`r9_model_ageing`](r9_model_ageing/) | Is the ageing harm model the cause of the drift penalty? |
| [`r10_no_refill`](r10_no_refill/) | What changes if the filter does not refill the lists? |
| [`r11_seeds`](r11_seeds/) | Do the conclusions hold for five model seeds? |
| [`r12_mismatch_yambda`](r12_mismatch_yambda/) | Does the pipeline mismatch found on KuaiRand also appear on Yambda? |
| [`r13_sample_size`](r13_sample_size/) | How do the results change with the number of calibration lists? |
| [`r14_review_checks`](r14_review_checks/) | What changes with the real user mix, and can margin and drift rate predict a broken promise? |
| [`replace_floor`](replace_floor/) | Why can Replace not reach strict targets on Yambda? |
