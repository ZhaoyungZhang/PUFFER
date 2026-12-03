-- Reproduction for missing normalization of NOT (x <> y) in join predicates.
--
-- The two tested queries are logically equivalent. The reference query uses
-- an equality join key, while the test query expresses the same condition as
-- NOT (x <> y). Both queries should receive comparable non-Cartesian plans.


DROP DATABASE IF EXISTS puffer_case_tidb_69933;
CREATE DATABASE puffer_case_tidb_69933;
USE puffer_case_tidb_69933;

SET SESSION tidb_opt_enable_hash_join = ON;

CREATE TABLE digits (
  d TINYINT NOT NULL PRIMARY KEY
);

INSERT INTO digits VALUES
  (0), (1), (2), (3), (4), (5), (6), (7), (8), (9);

CREATE TABLE seq (
  n INT NOT NULL PRIMARY KEY
);

INSERT INTO seq(n)
SELECT
  ones.d
    + tens.d * 10
    + hundreds.d * 100
    + thousands.d * 1000
    + 1 AS n
FROM digits AS ones
CROSS JOIN digits AS tens
CROSS JOIN digits AS hundreds
CROSS JOIN digits AS thousands
WHERE ones.d
    + tens.d * 10
    + hundreds.d * 100
    + thousands.d * 1000 < 6000;

CREATE TABLE t1 (
  c0 BIGINT,
  c1 BIGINT,
  c2 DOUBLE,
  KEY i_t1_c1 (c1)
);

CREATE TABLE t2 (
  c0 BIGINT,
  c1 BIGINT,
  c2 DOUBLE,
  c3 VARCHAR(64),
  c4 BIGINT,
  c5 DOUBLE,
  c6 VARCHAR(64)
);

CREATE TABLE t3 (
  c0 BIGINT,
  c1 BIGINT,
  c2 DOUBLE,
  c3 VARCHAR(64),
  c4 BIGINT,
  KEY i_t3_c0 (c0),
  KEY i_t3_c0_c1 (c0, c1)
);

-- t1.c1 matches t3.c0 for all 6000 rows.
INSERT INTO t1(c0, c1, c2)
SELECT
  n,
  1000000 + n,
  n MOD 5
FROM seq;

-- Only the first 10 t2.c1 values match t3.c1.
INSERT INTO t2(c0, c1, c2, c3, c4, c5, c6)
SELECT
  n,
  CASE WHEN n <= 10 THEN 3000000 + n ELSE 2000000 + n END,
  n * 1.0,
  CONCAT('t2_', n),
  n,
  n * 2.0,
  CONCAT('payload_', n MOD 10)
FROM seq;

INSERT INTO t3(c0, c1, c2, c3, c4)
SELECT
  1000000 + n,
  3000000 + n,
  n * 3.0,
  CONCAT('t3_', n),
  n
FROM seq;

DROP TABLE seq;
DROP TABLE digits;

ANALYZE TABLE t1;
ANALYZE TABLE t2;
ANALYZE TABLE t3;

