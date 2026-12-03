SELECT /*+ INDEX(t0 idx_t0_c1) */ t0.c1, COUNT(*) FROM t0 INNER JOIN t1 ON t0.c3 = t1.c0 WHERE t0.c2 = 10 GROUP BY t0.c1
