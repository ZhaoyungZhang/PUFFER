-- Reproduction: missed early-stop plan for DISTINCT + ORDER BY + LIMIT over CROSS JOIN.
--
-- The projected column and ordering key come only from t0.
-- The other cross-joined tables only determine whether the result is empty.
-- A semantically equivalent EXISTS rewrite can read only a few rows, while the
-- original query evaluates the full Cartesian product before DISTINCT/TOP-K.


SET plan_cache_mode = force_custom_plan;
SET reorder_joins_limit = 8;
SET distsql = off;

DROP TABLE IF EXISTS dol_cross_t0;
DROP TABLE IF EXISTS dol_cross_t1;
DROP TABLE IF EXISTS dol_cross_t2;

CREATE TABLE dol_cross_t0 (
  id INT PRIMARY KEY,
  c0 INT NOT NULL
);

CREATE TABLE dol_cross_t1 (
  id INT PRIMARY KEY,
  pad INT NOT NULL
);

CREATE TABLE dol_cross_t2 (
  id INT PRIMARY KEY,
  pad INT NOT NULL
);

-- t0 has 100 candidate values. t1 and t2 are only used by the CROSS JOIN;
-- they do not affect the projected value except by being non-empty.
INSERT INTO dol_cross_t0 (id, c0)
SELECT i, i
FROM generate_series(1, 100) AS g(i);

INSERT INTO dol_cross_t1 (id, pad)
SELECT i, i % 17
FROM generate_series(1, 1000) AS g(i);

INSERT INTO dol_cross_t2 (id, pad)
SELECT i, i % 23
FROM generate_series(1, 500) AS g(i);

CREATE INDEX dol_cross_t0_c0_idx ON dol_cross_t0 (c0);

ANALYZE dol_cross_t0;
ANALYZE dol_cross_t1;
ANALYZE dol_cross_t2;

