# RQ2 & RQ3: Ablation Study Data (Data-Aware Generation & Two-Stage Performance Oracle)

This directory contains the final summary CSV tables for **Section 6.3 (RQ2: Data-Aware Test-Case Generation)** and **Section 6.4 (RQ3: Two-Stage Performance Test Oracle)** across all five target DBMSs: MySQL 9.7.1, MariaDB 12.3.2, TiDB v8.5.0, CockroachDB v26.2.2, and OceanBase v4.5.0.0.

---

## 1. Directory Contents

- [`TABLE3_DATAGEN_ABLATION.csv`](TABLE3_DATAGEN_ABLATION.csv): Multi-granularity database generation ablation (**Table 3**: `Random`, `Column`, `+Intra`, `+Inter`, `Full` at $p_{\mathrm{bind}}=0.5$), including validated PPIs, `PPI/kQ`, L2 families, plan diversity ($\Delta(P_{\mathrm{d}}, P')$ signatures), empty-join rates, geometric mean yield, `>= 100×` PPIs, and `Default >= 20 s` issues.
- [`FIG6_PBIND_ABLATION.csv`](FIG6_PBIND_ABLATION.csv): Data-aware predicate-binding probability sweep (**Figure 6**: $p_{\mathrm{bind}} \in \{0.0, 0.25, 0.5, 0.75, 1.0\}$ under `Full` data), including pooled PPIs, relative yield, `>= 100×` PPIs, `With WHERE` vs. `No WHERE` split, per-DBMS and mean empty-result rates, and predicate-binding overhead.
- [`SEC64_PIPELINE_FUNNEL.csv`](SEC64_PIPELINE_FUNNEL.csv): Section 6.4 multi-stage oracle funnel totals across all five DBMSs (`1,961,922` variant pairs → `319,477` distinct timed → `6,653` Stage I candidates → `2,980` L1 pairs → `748` L2 families → `256` validated PPIs).
- [`FIG7AB_ORACLE_BREAKDOWN.csv`](FIG7AB_ORACLE_BREAKDOWN.csv): Per-DBMS and 5-DBMS aggregate breakdown backing **Figure 7(a)** (`Large-only` `10×` vs. `Selective` `1×+10×`) and **Figure 7(b)** (Stage I single-signal `Cost-only` vs. `Runtime-only` miss rates), plus L3 validation time savings.
- [`FIG7C_SCALEUP_COMPARISON.csv`](FIG7C_SCALEUP_COMPARISON.csv): `10×` scale-up comparison between `PDG-IR`, `Row Duplication`, and `Uniform Append` across 38 audited 8-hour representatives (**Figure 7(c)**).
- [`TABLE4_ORACLE_ABLATION.csv`](TABLE4_ORACLE_ABLATION.csv): End-to-end test oracle ablation across five DBMSs (**Table 4**: `Large-only (10×)`, `Without L2`, `Without L3`, and `PUFFER (Full)`).
- [`TABLE5_EXTERNAL_TRANSFER.csv`](TABLE5_EXTERNAL_TRANSFER.csv): Transfer of PUFFER's unmodified Stage II consolidation (`L1`/`L2`) across the five RQ1 external baselines (**Table 5**: `PUPPY`, `HULK`, `AMOEBA`, `SCor`, `CERT`).

---

## 2. RQ2: Data-Aware Test-Case Generation (Section 6.3 — Table 3 & Figure 6)

### 2.1 Multi-Granularity Database Generation Ablation — Table 3

Comparison across five data-generation profiles at $p_{\mathrm{bind}} = 0.5$ (`PPI (PPI/kQ)`):

| DBMS / Metric | Random (SQLancer) | Column | +Intra | +Inter | Full | Max Gain |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **MySQL** | 11 (0.10) | 39 (0.49) | 64 (0.41) | 68 (0.57) | **78 (0.63)** | ↑609% (540%) |
| **MariaDB** | 53 (0.53) | 89 (**1.40**) | 106 (1.40) | 118 (1.13) | **121** (0.89) | ↑128% (167%) |
| **TiDB** | 14 (0.56) | 16 (0.81) | 17 (0.81) | 16 (0.62) | **26 (1.09)** | ↑86% (92%) |
| **CockroachDB** | 18 (3.77) | 18 (1.52) | 21 (**4.09**) | 22 (2.33) | **23** (2.08) | ↑28% (9%) |
| **OceanBase** | 3 (0.14) | 5 (0.17) | 6 (0.29) | 6 (**0.32**) | **8** (0.27) | ↑167% (129%) |
| **GeoMean (PPI)** | 1.00× | 1.63× | 2.01× | 2.07× | **2.52×** | **↑152%** |
| **>= 100× PPIs** | 19 | 44 | 45 | 68 | **74** | **↑289%** |
| **Default >= 20 s** | 9 | 38 | 32 | 61 | **63** | **↑600%** |
| **Plan Diversity** | 91 | 157 | 192 | 204 | **230** | **↑153%** |

### 2.2 Data-Aware Predicate Binding Sweep ($p_{\mathrm{bind}}$) — Figure 6

Effect of varying $p_{\mathrm{bind}} \in \{0.0, 0.25, 0.5, 0.75, 1.0\}$ under `Full` data across all five DBMSs:

| $p_{\mathrm{bind}}$ | Pooled PPIs | Mean Rel. PPI | >= 100× PPIs | `With WHERE` PPIs | `No WHERE` PPIs | Pooled L2 | Mean Empty-Result Rate | Per-DBMS Empty-Result Rate (MySQL / MariaDB / TiDB / CRDB / OB) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0.0** | 126 | 1.00× | 41 | 72 | 54 | 345 | 55.5% | 68.1% / 50.3% / 57.8% / 42.9% / 58.3% |
| **0.25** | 227 | 1.86× | 68 | 152 | 75 | 654 | 46.5% | 56.2% / 43.5% / 47.9% / 37.1% / 47.8% |
| **0.5 (Default)** | **256** | **2.29×** | **74** | **199** (2.76×) | 57 | **748** | **37.6%** | **44.3% / 36.3% / 38.2% / 32.5% / 36.7%** |
| **0.75** | 214 | 1.84× | 66 | 178 | 36 | 638 | 28.4% | 33.1% / 29.0% / 28.8% / 24.8% / 26.4% |
| **1.0** | 191 | 1.73× | 52 | 191 | 0 | 627 | **19.3%** | 20.8% / 20.0% / 19.9% / 20.9% / 15.1% |

- At $p_{\mathrm{bind}} = 0.5$, in-memory predicate binding adds **0.19 ms** per query across the five engines while lifting base-query throughput **2.44×** vs. $p_{\mathrm{bind}} = 0.0$.

---

## 3. RQ3: Two-Stage Performance Test Oracle (Section 6.4 — Figure 7, Table 4, & Table 5)

### 3.1 Per-DBMS Oracle Breakdown & 10× Scale-Up — Figure 7(a)–(c)

| DBMS | `Large-only` (10×) Variants / L2 / PPIs (>= 100×) | `Selective` (1×+10×) Variants / L2 / PPIs (>= 100×) | Stage I Cells (`A / B / C / D / G`) | Cost-Only Missed (`D+G`) | Runtime-Only Missed | L3 Time Without L2 -> With L2 (Saved) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **MySQL** | 81.1K / 27 / 15 (1) | **542.8K / 120 / 78 (31)** (+420%) | `18 / 1 / 0 / 8 / 51` | 59 / 78 (**75.6%**) | 35 / 78 (**44.9%**) | 59.2 m -> **29.9 m** (-49.5%) |
| **MariaDB** | 18.0K / 37 / 13 (7) | **1,071.9K / 279 / 121 (40)** (+831%) | `49 / 10 / 4 / 23 / 35` | 58 / 121 (**47.9%**) | 39 / 121 (**32.2%**) | 293.4 m -> **67.3 m** (-77.0%) |
| **TiDB** | 4.7K / 30 / 8 (0) | **107.9K / 119 / 26 (0)** (+225%) | `3 / 1 / 0 / 3 / 19` | 22 / 26 (**84.6%**) | 6 / 26 (**23.1%**) | 40.9 m -> **23.2 m** (-43.3%) |
| **CockroachDB** | 7.4K / 48 / 26 (0) | 114.5K / 209 / 23 (0) (-11.5%) | `0 / 0 / 0 / 1 / 22` | 23 / 23 (**100.0%**) | 4 / 23 (**17.4%**) | 129.9 m -> **45.0 m** (-65.3%) |
| **OceanBase** | 3.8K / 3 / 1 (0) | **124.8K / 21 / 8 (3)** (+700%) | `4 / 1 / 0 / 1 / 2` | 3 / 8 (**37.5%**) | 1 / 8 (**12.5%**) | 12.8 m -> **11.2 m** (-12.6%) |
| **Total (5 DBMSs)** | **115.1K / 145 / 63 (8)** | **1,961.9K / 748 / 256 (74)** (**+306%**) | **`74 / 13 / 4 / 36 / 129`** | **165 / 256 (64.5%)** | **85 / 256 (33.2%)** | **536.1 m -> 176.6 m (-67.1%)** |

- **Figure 7(c) (`PDG-IR` vs. naive `10×` scaling across 38 audited 8-hour representatives)**: `PDG-IR` achieves **92.3%** data fidelity, **84.2%** exact plan-pair amplification, and **68.4%** meeting both (vs. **15.4% / 60.5% / 10.5%** for `Row Duplication` and **17.1% / 65.8% / 0.0%** for `Uniform Append`), at **≤ 1.1 s** mean scale-up overhead.

### 3.2 Oracle Variant Ablation — Table 4

| Oracle Variant | PPIs | >= 100× | Val. Time (m) | PPIs/h | Family Recall | Audited Precision |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Large-only (10×)** | 63 | 8 | 39.7 | 11.1 | – | 98.4% |
| **Without L2 (all L1)** | 332 (1,060 L1 passes) | 113 | 536.1 | 23.8 | 100.0% | 94.3% |
| **Without L3 (Stage I + L2)** | 748 | – | 0.0 | – | 75.3% | 32.4% |
| **PUFFER (Full)** | **256** | **74** | **176.6** | **32.0** | **75.3%** | **94.5%** |

### 3.3 Transfer of Stage II (L1/L2) to External Baselines — Table 5

| External Tool | Raw | L1 | L2 (Red.%) | Top-1 Family Recall | Stage II Impact |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **PUPPY (4 DBMSs)** | 302 | 29 | 25 (91.7%) | 100.0% | 12.1× cut |
| **HULK (4 DBMSs)** | 103 | 65 | 52 (49.5%) | 97.3% | 2.0× cut |
| **AMOEBA (CRDB)** | 41 | 24 | 22 (46.3%) | 88.9% | 1.9× cut |
| **SCor (4 DBMSs)** | 3,417 | 495 | 19 (99.4%) | 78.9% | 180× cut |
| **CERT (3 DBMSs)** | 751 | 83 | 54 (92.8%) | 75.0% | 84.8% CE FP cut & 100% non-slowdown removal |
| **Total (5 Tools)** | **4,614** | **696** | **172 (96.3%)** | **91.8%** | **26.8× cut** |
