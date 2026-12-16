-- P3. Costo de las reasignaciones: MTTR y SLA por número de reasignaciones.
-- horas_extra_mediana compara la mediana de cada tramo de reasignaciones con la de 0.
CREATE VIEW analisis.p3_reasignaciones AS
WITH base AS (
    SELECT CASE WHEN reasignaciones >= 5 THEN '5+' ELSE reasignaciones::text END AS reasignaciones,
           least(reasignaciones, 5) AS orden, horas_resolucion, cumple_sla
    FROM dw.fact_incidente
), agg AS (
    SELECT orden, reasignaciones, count(*) AS incidentes,
           round(percentile_cont(0.5) WITHIN GROUP (ORDER BY horas_resolucion)::numeric, 2) AS mttr_mediana_h,
           round(percentile_cont(0.9) WITHIN GROUP (ORDER BY horas_resolucion)::numeric, 2) AS mttr_p90_h,
           round(sum(horas_resolucion), 1) AS horas_resolucion_total,
           round(100.0 * avg(cumple_sla::int), 1) AS pct_sla
    FROM base GROUP BY 1, 2
)
SELECT orden, reasignaciones, incidentes,
       round(100.0 * incidentes / sum(incidentes) OVER (), 1)               AS pct_incidentes,
       mttr_mediana_h, mttr_p90_h,
       mttr_mediana_h - first_value(mttr_mediana_h) OVER (ORDER BY orden)  AS horas_extra_mediana,
       horas_resolucion_total,
       round(100.0 * horas_resolucion_total / sum(horas_resolucion_total) OVER (), 1) AS pct_horas_resolucion,
       pct_sla
FROM agg
ORDER BY orden;
