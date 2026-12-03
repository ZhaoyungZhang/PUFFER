# RQ4: Real-World Impact — Reported Issue Catalog

This directory provides machine-readable summary tables for the **58 optimizer-induced performance issues** uncovered by **PUFFER** across five production relational and distributed DBMSs (**Section 6.5, RQ4: Table 6 and Figure 8**).

Each of the **58** reported issues links directly to its public, login-free official issue tracker entry in the root repository [`README.md`](../../README.md#detected-performance-issues-58-bug-catalog), where self-contained reproduction SQL, paired query plans, runtime measurements, and developer confirmation records are archived.

- [`issue_data_volumes.csv`](issue_data_volumes.csv): Machine-readable table of all 58 reported issues (DBMS, issue ID, public tracker URL, vendor triage status, table count, per-table row counts, largest base-table scale `max_rows_per_table`, total row count, and measured slowdown factor).
- [`issue_component_counts.csv`](issue_component_counts.csv): Per-DBMS optimizer component breakdown (`LO`, `CE`, `CM`, `PO`).

---

## Summary by DBMS, Optimizer Component, Size, and Slowdown (Table 6 & Figure 8)

| DBMS | All | Severity / Type | Status | LO (Logical Opt.) | CE (Cardinality Est.) | CM (Cost Model) | PO (Physical Opt.) | Median Max Rows / Table | Median Total Size (Rows) | Median Slowdown |
| :--- | :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **MySQL (9.7.1)** | 15 | S5 Performance (15) | Confirmed (15) | 3 | 3 | 2 | 7 | 1,874 | 3,164 | **82.2×** |
| **MariaDB (12.3.2)** | 10 | Major (9), New Feature (1) | Confirmed (10) | 3 | 1 | 5 | 1 | 13,550 | 21,450 | **36.1×** |
| **TiDB (v8.5.0)** | 18 | Moderate (18) | Confirmed (16), Fixed (2) | 8 | 1 | 5 | 4 | 7,598 | 14,570 | **90.7×** |
| **CockroachDB (v26.2.2)** | 7 | Enhancement (7) | Confirmed (7) | 5 | 1 | 0 | 1 | 6,000 | 18,000 | **67.8×** |
| **OceanBase (v4.5.0.0)** | 8 | Performance (1), Enhancement (2), Pending (5) | Confirmed (3), Submitted (5; 1 w/ Fix PR) | 5 | 1 | 1 | 1 | 17,680 | 20,000 | **63.4×** |
| **Total / Overall** | **58** | **Performance (43), Enhancement (10), Pending (5)** | **Confirmed (51), Fixed (2), Submitted (5)** | **24** | **7** | **13** | **14** | **6,748** | **17,500** | **66.9×** |

- **Small data, big slowdowns (Figure 8)**: Across all 58 reports, the median largest base-table scale is **6.7K rows** (**62.1%** use ≤ 10K rows/table, **20.7%** use ≤ 1K rows/table, **72.4%** stay below 50K rows/table, and **86.2%** use ≤ 100K rows/table), with a **17,500-row** median total database size across 2–4 tables. Across the 56 issues with measured paired runtimes (excluding two pure cardinality/statistics defects, MySQL `#120902` and TiDB `#69931`), the median slowdown reaches **66.9×**: **80.4%** (**45 / 56**) exceed 10×, **39.3%** (**22 / 56**) exceed 100×, and **16.1%** (**9 / 56**) surpass 1,000×, peaking at **43,083×** in TiDB (`#69922`) and reaching **4,359.1×** on only 1,600 rows in CockroachDB (`CRDB-65623`).

See the main repository [`README.md`](../../README.md#detected-performance-issues-58-bug-catalog) for the full 58-bug catalog with direct links to official issue trackers, optimizer components, validation database row counts, and measured slowdowns.
