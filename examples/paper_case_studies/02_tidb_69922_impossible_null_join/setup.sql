-- Reproduction for missed contradiction elimination in nullable equality joins.
-- Tested query condition:
--   t1.c0 IS NULL AND t1.c0 = t0.c0
-- Ordinary equality is NULL-rejecting, so the INNER JOIN cannot return rows.


DROP DATABASE IF EXISTS puffer_case_tidb_69922;
CREATE DATABASE puffer_case_tidb_69922;
USE puffer_case_tidb_69922;

SELECT VERSION() AS tidb_version;
SHOW VARIABLES LIKE 'tidb_cost_model_version';
SHOW VARIABLES LIKE 'tidb_isolation_read_engines';

SET SESSION tidb_isolation_read_engines = 'tikv,tidb';

CREATE TABLE t0 (
  id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  c0 BIGINT NULL,
  c3 VARCHAR(32) NOT NULL,
  INDEX i0(c0)
);

CREATE TABLE t1 (
  id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  c0 BIGINT NULL,
  c1 BIGINT NOT NULL,
  INDEX i1(c0, c1)
);

CREATE TABLE digits (
  n INT NOT NULL PRIMARY KEY
);

INSERT INTO digits VALUES
  (0),(1),(2),(3),(4),(5),(6),(7),(8),(9);

CREATE TABLE seq (
  n INT NOT NULL PRIMARY KEY
);

-- Generate 0 through 499999.
INSERT INTO seq(n)
SELECT d0.n
     + 10 * d1.n
     + 100 * d2.n
     + 1000 * d3.n
     + 10000 * d4.n
     + 100000 * d5.n
FROM digits AS d0
CROSS JOIN digits AS d1
CROSS JOIN digits AS d2
CROSS JOIN digits AS d3
CROSS JOIN digits AS d4
CROSS JOIN digits AS d5
WHERE d5.n < 5;

-- 100K matching non-NULL keys.
INSERT INTO t0(c0, c3)
SELECT 1000000 + n,
       CONCAT('nonnull_', n)
FROM seq
WHERE n < 100000;

INSERT INTO t1(c0, c1)
SELECT 1000000 + n,
       2000000 + n
FROM seq
WHERE n < 100000;

-- 500K NULL keys in each table.
INSERT INTO t0(c0, c3)
SELECT NULL,
       CONCAT('null_', n)
FROM seq;

INSERT INTO t1(c0, c1)
SELECT NULL,
       -1 - n
FROM seq;

ANALYZE TABLE t0;
ANALYZE TABLE t1;

DROP TABLE seq;
DROP TABLE digits;
