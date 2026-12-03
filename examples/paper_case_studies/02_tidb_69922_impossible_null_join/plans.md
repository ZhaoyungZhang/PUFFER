# Case Study 02: TiDB #69922 — Contradictory `IS NULL` and Derived `IS NOT NULL` Not Folded to `TableDual`

- **Official Report**: [TiDB #69922](https://github.com/pingcap/tidb/issues/69922) (`Confirmed`, Moderate)
- **DBMS Version**: TiDB `v8.5.0`
- **Counterfactual Variant**: Logical Rewrite (`WHERE t1.c0 IS NULL` vs. explicit empty-set oracle `WHERE 1 = 0`)
- **Dataset Size**: `1,200,000` rows (`600,000` per table: `500,000` `NULL` keys + `100,000` non-`NULL` matching keys)
- **Peak Slowdown**: **43,083.0×** (5-run warm median: `21.8 ms` vs. `506 ns`; cold `EXPLAIN ANALYZE`: `400.8 ms`)

---

## Why This Matters

Ordinary equality `t1.c0 = t0.c0` in an `INNER JOIN` is `NULL`-rejecting, so the join condition implies `t1.c0 IS NOT NULL` (which TiDB's predicate pushdown even derives explicitly in `Selection_56`: `not(isnull(t1.c0))`). However, logical optimization does not combine the index range `[NULL, NULL]` (or the predicate `t1.c0 IS NULL`) with the derived `not(isnull(t1.c0))` to fold the empty branch into `TableDual`. As a result, TiDB executes an `IndexRangeScan` over all **500,000 `NULL` index keys** (`estCost = 71,259,606.27`) before discarding every row in `Selection_56`, whereas an explicit unsatisfiable predicate folds immediately to `TableDual_13` (`estCost = 0.00`).

---

## Observed `EXPLAIN` / `EXPLAIN ANALYZE` Plans (TiDB `v8.5.0`)

### Default Query (`query_default.sql`: `WHERE t1.c0 IS NULL`)
- 5-run warm median root runtime: **`21.8 ms`** (`24.2ms, 22.7ms, 21.5ms, 21.8ms, 21.7ms`) · `estCost`: **`71,259,606.27`**
- Cold `EXPLAIN ANALYZE`: **`400.8 ms`**, processing `500,000` keys in `IndexRangeScan_55` and returning `0` rows

```text
+--------------------------------------+----------+-----------+----------------------------+----------------------------------------------------------------------------------------------------------+
| id                                   | estRows  | task      | access object              | operator info                                                                                            |
+--------------------------------------+----------+-----------+----------------------------+----------------------------------------------------------------------------------------------------------+
| Projection_12                        | 2.00     | root      |                            | ...t1.c1, ...t0.c0                                                                                       |
| └─TopN_15                            | 2.00     | root      |                            | ...t0.c3, ...t0.c0:desc, offset:0, count:2                                                               |
|   └─IndexHashJoin_27                 | 6258.15  | root      |                            | inner join, outer key:...t1.c0, inner key:...t0.c0, equal cond:eq(...t1.c0, ...t0.c0)                    |
|     ├─IndexReader_57(Build)          | 1263.54  | root      |                            | index:Selection_56                                                                                       |
|     │ └─Selection_56                 | 1263.54  | cop[tikv] |                            | not(isnull(...t1.c0))                                                                                    |
|     │   └─IndexRangeScan_55          | 1280.00  | cop[tikv] | table:t1, index:i1(c0, c1) | range:[NULL,NULL], keep order:false                                                                      |
|     └─IndexLookUp_24(Probe)          | 7722.07  | root      |                            | ...                                                                                                      |
+--------------------------------------+----------+-----------+----------------------------+----------------------------------------------------------------------------------------------------------+
```

### Counterfactual Oracle (`query_alt.sql`: `WHERE 1 = 0`)
- 5-run median root runtime: **`506 ns`** (`551ns, 621ns, 506ns, 441ns, 483ns`) · `estCost`: **`0.00`**

```text
+--------------+---------+------+---------------+---------------+
| id           | estRows | task | access object | operator info |
+--------------+---------+------+---------------+---------------+
| TableDual_13 | 0.00    | root |               | rows:0        |
+--------------+---------+------+---------------+---------------+
```
