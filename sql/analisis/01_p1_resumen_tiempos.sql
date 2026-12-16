-- P1. KPIs de tiempo y servicio por prioridad, más una fila Total.
-- MTTR = resolved_at - opened_at, solo incidentes resueltos (1,556 se cerraron sin resolverse).
CREATE VIEW analisis.p1_resumen_tiempos AS
SELECT coalesce(p.prioridad, 'Total')                                              AS prioridad,
       count(*)                                                                    AS incidentes,
       count(*) FILTER (WHERE f.resuelto)                                          AS resueltos,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY f.horas_resolucion)::numeric, 2) AS mttr_mediana_h,
       round(percentile_cont(0.9) WITHIN GROUP (ORDER BY f.horas_resolucion)::numeric, 2) AS mttr_p90_h,
       round(avg(f.horas_resolucion), 2)                                           AS mttr_promedio_h,
       round(100.0 * avg(f.cumple_sla::int), 1)                                    AS pct_sla,
       round(100.0 * avg((f.reasignaciones > 0)::int), 1)                          AS pct_reasignados,
       round(100.0 * avg((f.reaperturas > 0)::int), 1)                             AS pct_reabiertos,
       round(100.0 * count(*) FILTER (WHERE f.resuelto AND f.reasignaciones = 0)
                   / nullif(count(*) FILTER (WHERE f.resuelto), 0), 1)             AS pct_resueltos_sin_reasignar
FROM dw.fact_incidente f
JOIN dw.dim_prioridad p USING (prioridad_key)
GROUP BY GROUPING SETS ((p.prioridad), ())
ORDER BY grouping(p.prioridad), p.prioridad;
