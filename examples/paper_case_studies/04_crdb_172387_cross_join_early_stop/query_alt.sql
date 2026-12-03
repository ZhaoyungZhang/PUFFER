SELECT top_t0.ref0
FROM (
  SELECT DISTINCT a.c0 AS ref0
  FROM dol_cross_t0@{FORCE_INDEX=dol_cross_t0_c0_idx,DESC} AS a
  ORDER BY a.c0 DESC
  LIMIT 1
) AS top_t0
WHERE EXISTS (SELECT 1 FROM dol_cross_t1 LIMIT 1)
  AND EXISTS (SELECT 1 FROM dol_cross_t2 LIMIT 1);
