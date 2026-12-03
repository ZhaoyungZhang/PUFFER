SELECT t1.c1 AS ref0, t2.c1 AS ref1
FROM t3
INNER JOIN t1 ON t3.c0 >= t1.c1 AND t3.c0 <= t1.c1
INNER JOIN t2 ON t3.c1 >= t2.c1 AND t3.c1 <= t2.c1
WHERE t2.c1 <= 1596112929;
