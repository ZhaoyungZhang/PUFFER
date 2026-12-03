# RQ1: End-to-End Comparison with State-of-the-Art Baselines

This directory contains the final paper datasets and code-coverage trajectories comparing **PUFFER** against five state-of-the-art black-box DBMS performance testing tools over 8-hour budgets across MySQL 9.7.1, MariaDB 12.3.2, TiDB v8.5.0, and CockroachDB v26.2.2 (**Section 6.2, RQ1: Table 2 and Figure 5**).

---

## 1. Directory Contents

- [`TABLE2_BASELINE_COMPARISON.csv`](TABLE2_BASELINE_COMPARISON.csv): Final **Table 2** metrics (base-table scale, test cases/h, emitted PPIs, audited unique issues, normalized `Uniq./h`, first-hour unique issues, `>= 10×` / `>= 100×` counts, and pooled median slowdowns).
- [`FIG5AB_DISCOVERY_TIMELINE.csv`](FIG5AB_DISCOVERY_TIMELINE.csv): Slowdown factors and discovery timestamps (`elapsed_min`) for all 82 unique issues across the six tools over 8-hour campaigns, backing **Figure 5(a)** (slowdown severity breakdown) and **Figure 5(b)** (cumulative unique-issue discovery timeline).
- [`FIG5C_ISSUE_OVERLAP.csv`](FIG5C_ISSUE_OVERLAP.csv): Cross-tool overlap breakdown across all **71** distinct issues, backing **Figure 5(c)**.
- [`RQ1_COVERAGE_SUMMARY.csv`](RQ1_COVERAGE_SUMMARY.csv) & [`RQ1_COVERAGE_8H.json`](RQ1_COVERAGE_8H.json): 8-hour query-optimizer and execution code-coverage trajectories and exclusive union shares, backing **Figure 5(d)** and the coverage analysis in Section 6.2 (plotted in [`rq1_opt_exec_coverage_8h.pdf`](rq1_opt_exec_coverage_8h.pdf) / [`rq1_opt_exec_coverage_8h.png`](rq1_opt_exec_coverage_8h.png)).

---

## 2. End-to-End 8-Hour Comparison — Table 2

| Tool | Scale | TC/h | MySQL (PPIs / Uniq.) | MariaDB (PPIs / Uniq.) | TiDB (PPIs / Uniq.) | CockroachDB (PPIs / Uniq.) | Overall PPIs | Overall Uniq. | Uniq./h | 1st-h |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **AMOEBA** | 100K | 0.2K | – / – | – / – | – / – | 41 / 4 | 41 | 4 | 0.50 | 0 |
| **CERT** | 1K | **2.9M** | 472 / 2 | – / – | 248 / 1 | 31 / 1 | 751 | 4 | 0.17 | 4 |
| **PUPPY** | 50K | 1.1K | 138 / 5 | 131 / 2 | 17 / 1 | 16 / 3 | 302 | 11 | 0.34 | 5 |
| **HULK** | 50K | 0.6K | 41 / 5 | 22 / 2 | 16 / 3 | 24 / 3 | 103 | 13 | 0.41 | 6 |
| **SCor** | 1M | 1.6K | 1,355 / 4 | 1,082 / 5 | 697 / 2 | 283 / 2 | 3,417 | 13 | 0.41 | 10 |
| **PUFFER** | **0.1K–10K** | **31.9K** | 165 / **11** | 146 / **9** | 38 / **11** | 62 / **6** | 411 | **37 (↑24)** | **1.16** | **27** |

*(Note: `Uniq.` reports newly discovered unique issues after excluding built-in regression seeds in PUPPY/HULK; `Uniq./h` normalizes unique issues by supported DBMS-hours across the 8-hour runs.)*

---

## 3. Key Findings Matching Figure 5(a)–(d)

- **Figure 5(a) — Slowdown Severity**: Out of PUFFER's **37** unique issues, **35** exceed a `10×` slowdown and **21** exceed `100×`, compared with at most **10** `>= 100×` issues for any baseline (SCor: 10; all other baselines: 0).
- **Figure 5(b) — Discovery Timeline**: PUFFER uncovers **16** unique issues within **15.5 min** and **27** within the first hour, continuing into hour 7 (`429.2 min`), achieving **19.5×–154.7×** higher throughput (`31.9K` base test cases/h) than execution-based baselines.
- **Figure 5(c) — Issue Overlap**: Across all **71** distinct issues uncovered by the six tools, **32 of PUFFER's 37 issues (86.5%)** are exclusive to PUFFER (`5` share mechanisms with HULK, PUPPY, or SCor; `0` overlap with AMOEBA or CERT).
- **Precision & Triage**: Stage II consolidation and selective `10×` validation condense **9,332** Stage I candidates by **95.6%** into **411** PPIs (`11.1` reports/unique issue) at **94.4%** audited precision.

### Figure 5(d) & 8-Hour Optimizer/Execution Code Coverage

All values match [`RQ1_COVERAGE_SUMMARY.csv`](RQ1_COVERAGE_SUMMARY.csv) and [`RQ1_COVERAGE_8H.json`](RQ1_COVERAGE_8H.json) ([PDF version](rq1_opt_exec_coverage_8h.pdf)):

![8-Hour Optimizer and Execution Coverage Curves](rq1_opt_exec_coverage_8h.png)

| Tool | Scope | 1 h Mean Cov. (%) | 8 h Mean Cov. (%) | Post-1h Gain (pp) | Mean Unique Share of 8 h Union (%) | Per-DBMS Unique Share (MySQL / MariaDB / TiDB / CRDB) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| **PUFFER** | 4 Shared DBMSs | 25.75% | **27.12%** | **+1.37 pp** | **11.64%** | **9.09% / 20.27% / 3.76% / 13.46%** |
| **PUPPY** | 4 Shared DBMSs | 26.18% | 26.54% | +0.36 pp | 0.52% | 0.78% / 0.72% / 0.10% / 0.47% |
| **HULK** | 4 Shared DBMSs | 25.65% | 25.88% | +0.23 pp | 0.14% | 0.02% / 0.04% / 0.06% / 0.44% |
| **SCor** | 4 Shared DBMSs | 18.17% | 18.59% | +0.42 pp | 1.38% | 1.52% / 2.39% / 0.81% / 0.80% |
| **CERT** | 3 DBMSs (vs. PUFFER **23.98%**) | 20.68% | 21.64% | +0.96 pp | 7.90% | 10.25% / – / 8.75% / 4.71% |
| **AMOEBA** | CockroachDB (vs. PUFFER **16.25%**) | 12.69% | 15.13% | +2.44 pp | 8.36% | – / – / – / 8.36% |
