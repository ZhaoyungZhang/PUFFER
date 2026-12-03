# Case Study 01: MariaDB `MDEV-40273` (Paper Figure 1) — Optimizer Misses Equality from `x >= y AND x <= y` Join Predicate

- **Official Report**: [MariaDB MDEV-40273](https://jira.mariadb.org/browse/MDEV-40273) (`Confirmed`, Major)
- **DBMS Version**: MariaDB `12.3.2` (default optimizer settings)
- **Counterfactual Variant**: Logical Rewrite (`x >= y AND x <= y` vs. `x = y`)
- **Dataset Size**: **3,000 rows** (`1,000` rows each in `t1`, `t2`, `t3`; `10` matching output rows with `checksum = 40000110`)
- **Measured Slowdown**: **3,642.6×** catalog median (`ANALYZE FORMAT=JSON` on this 1,000-row/table official Jira reproduction: `10,199.38 ms` vs. `3.05 ms` = **3,344×**)

---

## Why This Matters

This is the official Jira reproduction of the paper's motivating example (**Figure 1**, Section 1, and Section 5.2). On `NOT NULL` join columns, `t3.c0 >= t1.c1 AND t3.c0 <= t1.c1` is semantically equivalent to `t3.c0 = t1.c1` (and likewise for `t3.c1` and `t2.c1`). Because MariaDB's logical optimizer fails to fold paired `>=` / `<=` join predicates into equi-join keys, it loses indexed `ref` lookups and falls back to a **Block Nested-Loop (`BNL`) + `Range checked for each record`** plan (`cost = 153,895.56`, `10.20 s`) instead of an index-driven `t3 -> t1 -> t2` `ref` join (`cost = 2.10`, `3.05 ms`). *(Note: Paper Figure 1 presents a simplified 1-row-output 3-table illustration showing `4.6×` at `100` rows/table amplifying to `3,344×` at `1,000` rows/table, whereas this directory archives the official 10-row-output Jira reproduction for `MDEV-40273` with `3,642.6×` catalog median slowdown.)*

---

## Observed `EXPLAIN` & `ANALYZE FORMAT=JSON` Plans (MariaDB `12.3.2`)

### Default Query (`query_default.sql`: `>=` and `<=` Join Predicates)
- `EXPLAIN FORMAT=JSON` cost: **`153,895.56`** · `ANALYZE FORMAT=JSON` `r_total_time_ms`: **`10,199.38 ms`**

```text
+------+-------------+-------+-------+----------------------------+---------+---------+------+------+--------------------------------------------------------------+
| id   | select_type | table | type  | possible_keys              | key     | key_len | ref  | rows | Extra                                                        |
+------+-------------+-------+-------+----------------------------+---------+---------+------+------+--------------------------------------------------------------+
|    1 | SIMPLE      | t1    | index | i_t1_c1                    | i_t1_c1 | 8       | NULL | 1000 | Using index                                                  |
|    1 | SIMPLE      | t2    | range | i_t2_c1                    | i_t2_c1 | 8       | NULL | 1000 | Using where; Using index; Using join buffer (flat, BNL join) |
|    1 | SIMPLE      | t3    | ALL   | i_t3_c0,i_t3_c1,i_t3_c0_c1 | NULL    | NULL    | NULL | 1000 | Range checked for each record (index map: 0x7)               |
+------+-------------+-------+-------+----------------------------+---------+---------+------+------+--------------------------------------------------------------+
```

### Equivalent Equi-Join Rewrite (`query_alt.sql`: `=` Join Predicates)
- `EXPLAIN FORMAT=JSON` cost: **`2.10`** · `ANALYZE FORMAT=JSON` `r_total_time_ms`: **`3.05 ms`**

```text
+------+-------------+-------+-------+----------------------------+------------+---------+------------------------------------------+------+--------------------------+
| id   | select_type | table | type  | possible_keys              | key        | key_len | ref                                      | rows | Extra                    |
+------+-------------+-------+-------+----------------------------+------------+---------+------------------------------------------+------+--------------------------+
|    1 | SIMPLE      | t3    | index | i_t3_c0,i_t3_c1,i_t3_c0_c1 | i_t3_c0_c1 | 16      | NULL                                     | 1000 | Using where; Using index |
|    1 | SIMPLE      | t1    | ref   | i_t1_c1                    | i_t1_c1    | 8       | puffer_case_mariadb_mdev40273.t3.c0      | 1    | Using index              |
|    1 | SIMPLE      | t2    | ref   | i_t2_c1                    | i_t2_c1    | 8       | puffer_case_mariadb_mdev40273.t3.c1      | 1    | Using index              |
+------+-------------+-------+-------+----------------------------+------------+---------+------------------------------------------+------+--------------------------+
```

## Quick Reproduction

```bash
mariadb -h127.0.0.1 -P3306 -u<user> -p < setup.sql
mariadb -h127.0.0.1 -P3306 -u<user> -p puffer_case_mariadb_mdev40273 -e "ANALYZE FORMAT=JSON $(cat query_default.sql)"
mariadb -h127.0.0.1 -P3306 -u<user> -p puffer_case_mariadb_mdev40273 -e "ANALYZE FORMAT=JSON $(cat query_alt.sql)"
```
