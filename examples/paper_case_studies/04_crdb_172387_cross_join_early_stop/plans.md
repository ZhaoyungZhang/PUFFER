# Case Study 04: CockroachDB `CRDB-65623 / #172387` — `DISTINCT ORDER BY LIMIT 1` Over `CROSS JOIN` on 1,600 Rows

- **Official Report**: [CockroachDB #172387 (`CRDB-65623`)](https://github.com/cockroachdb/cockroach/issues/172387) (`Confirmed`, Enhancement)
- **DBMS Version**: CockroachDB `CCL v26.2.2`
- **Counterfactual Variant**: Equivalence Rewrite (`EXISTS` existence guard vs. full Cartesian join)
- **Dataset Size**: **1,600 rows** (`100` in `dol_cross_t0`, `1,000` in `dol_cross_t1`, `500` in `dol_cross_t2`)
- **Measured Slowdown**: **4,359.1×** (observed `EXPLAIN ANALYZE` on 1,600 rows: `3.4 s` / `50,000,000` cross-product rows vs. `835 µs` / `4` KV rows decoded)

---

## Why This Matters

This case directly exemplifies PUFFER's **"Small Data, Big Slowdowns"** thesis. On a compact **1,600-row** instance, the unreferenced cross-joined tables `b` and `c` only test non-emptiness because `DISTINCT` collapses duplicates and only `a.c0` is projected/ordered. Yet CockroachDB's optimizer materializes the entire **50,000,000-row** Cartesian product (`100 × 1,000 × 500`) before `distinct-on` and `top-k(1)` (`3.4 s`), whereas an equivalent `EXISTS` plan decodes only **4 KV rows** total (`2` from `dol_cross_t0` + `1` from `dol_cross_t1` + `1` from `dol_cross_t2`) and finishes in **`835 µs`**.

---

## Observed `EXPLAIN (OPT)` & `EXPLAIN ANALYZE` Plans (CockroachDB `v26.2.2`)

### Default Query (`query_default.sql`)
- `execution time: 3.4s` · `actual row count: 50,000,000` at `cross join` · `rows decoded from KV: 1,600`

```text
top-k
 ├── k: 1
 └── distinct-on
      └── inner-join (cross)
           ├── inner-join (cross)
           │    ├── scan dol_cross_t1 [as=b]
           │    ├── scan dol_cross_t0 [as=a]
           │    └── filters (true)
           ├── scan dol_cross_t2 [as=c]
           └── filters (true)
```

### Equivalent `EXISTS` Rewrite (`query_alt.sql`)
- `execution time: 835µs` · `rows decoded from KV: 4`

```text
• root
├── • filter (COALESCE(@S1, false) AND COALESCE(@S2, false))
│   └── • limit (count: 1)
│       └── • distinct (distinct on: c0, order key: c0)
│           └── • revscan table: dol_cross_t0@dol_cross_t0_c0_idx (KV rows decoded: 2)
├── • subquery @S1: (SELECT 1 FROM dol_cross_t1 LIMIT 1) (KV rows decoded: 1)
└── • subquery @S2: (SELECT 1 FROM dol_cross_t2 LIMIT 1) (KV rows decoded: 1)
```
