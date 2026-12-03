# Case Study 03: TiDB #69933 (`Fixed`) — `NOT (x <> y)` Join Predicate Fails Equi-Join Normalization

- **Official Report**: [TiDB #69933](https://github.com/pingcap/tidb/issues/69933) (**`Fixed`**, Moderate)
- **DBMS Version**: TiDB `v8.5.0`
- **Counterfactual Variant**: Logical Rewrite (`NOT (t3.c1 <> t2.c1)` vs. `t3.c1 = t2.c1`)
- **Dataset Size**: `18,000` rows (`6,000` rows each in `t1`, `t2`, `t3`; `10` matching output rows)
- **Measured Slowdown**: **301.7×** (5-run median: `2.10 s` vs. `6.96 ms`)

---

## Why This Matters

In 3-valued SQL logic, `NOT (t3.c1 <> t2.c1)` inside an `INNER JOIN` `ON` clause is semantically equivalent to `t3.c1 = t2.c1` (both return `10` rows with checksum `40000110`). However, TiDB's logical optimizer did not normalize `NOT (ne(a, b))` into `eq(a, b)` during join-key extraction, causing `HashJoin_16` to fall back to a **`CARTESIAN inner join`** (`estRows = 11,964,000`, `estCost = 10,900,375.35`, `2.10 s`) instead of a keyed `HashJoin_31` (`estRows = 1,994`, `estCost = 2,427,439.95`, `6.96 ms`). Following our report, TiDB developers fixed this defect upstream.

---

## Observed `EXPLAIN` Plans (TiDB `v8.5.0`)

### Unnormalized Form (`query_default.sql`: `NOT (t3.c1 <> t2.c1)`)
- 5-run median root runtime: **`2.10 s`** (`2.13s, 1.78s, 2.10s, 1.98s, 2.10s`) · `estCost`: **`10,900,375.35`**

```text
+---------------------------------+-------------+-----------+------------------------------------+----------------------------------------------------------------------------------------+
| id                              | estRows     | task      | access object                      | operator info                                                                          |
+---------------------------------+-------------+-----------+------------------------------------+----------------------------------------------------------------------------------------+
| Projection_14                   | 11964000.00 | root      |                                    | ...t1.c1, ...t2.c1                                                                     |
| └─HashJoin_16                   | 11964000.00 | root      |                                    | CARTESIAN inner join, other cond:not(ne(...t3.c1, ...t2.c1))                           |
|   ├─TableReader_19(Build)       | 1994.00     | root      |                                    | data:Selection_18                                                                      |
|   │ └─Selection_18              | 1994.00     | cop[tikv] |                                    | le(...t2.c1, 1596112929)                                                               |
|   │   └─TableFullScan_17        | 6000.00     | cop[tikv] | table:t2                           | keep order:false, stats:pseudo                                                         |
|   └─MergeJoin_20(Probe)         | 6000.00     | root      |                                    | inner join, left key:...t3.c0, right key:...t1.c1                                      |
+---------------------------------+-------------+-----------+------------------------------------+----------------------------------------------------------------------------------------+
```

### Normalized Equi-Join (`query_alt.sql`: `t3.c1 = t2.c1`)
- 5-run median root runtime: **`6.96 ms`** (`13.6ms, 7.29ms, 6.84ms, 6.84ms, 6.96ms`) · `estCost`: **`2,427,439.95`**

```text
+------------------------------------+---------+-----------+------------------------------------+------------------------------------------------------------+
| id                                 | estRows | task      | access object                      | operator info                                              |
+------------------------------------+---------+-----------+------------------------------------+------------------------------------------------------------+
| Projection_14                      | 1994.00 | root      |                                    | ...t1.c1, ...t2.c1                                         |
| └─HashJoin_29                      | 1994.00 | root      |                                    | inner join, equal:[eq(...t3.c0, ...t1.c1)]                 |
|   ├─HashJoin_31(Build)             | 1994.00 | root      |                                    | inner join, equal:[eq(...t2.c1, ...t3.c1)]                 |
|   │ ├─TableReader_34(Build)        | 1994.00 | root      |                                    | data:Selection_33                                          |
|   │ └─IndexReader_37(Probe)        | 6000.00 | root      | table:t3, index:i_t3_c0_c1(c0, c1) | le(...t3.c1, 1596112929), not(isnull(...t3.c1))             |
|   └─IndexReader_39(Probe)          | 6000.00 | root      | table:t1, index:i_t1_c1(c1)        | keep order:false                                           |
+------------------------------------+---------+-----------+------------------------------------+------------------------------------------------------------+
```
