-- P2. Carga y tiempo por grupo de asignación, atribuyendo cada tramo al grupo que lo tenía.
-- Solo tramos de Entrada, Trabajo y Espera. Incluye ranking y Pareto del tiempo, y los KPIs
-- de los incidentes que el grupo cerró (grupo final).
CREATE VIEW analisis.p2_grupos AS
WITH tramos AS (
    SELECT t.grupo_key, t.incidente_key, e.tipo, t.horas
    FROM dw.fact_tramo t JOIN dw.dim_estado e USING (estado_key)
    WHERE e.tipo IN ('Entrada', 'Trabajo', 'Espera')
), por_incidente AS (
    SELECT grupo_key, incidente_key, sum(horas) AS horas FROM tramos GROUP BY 1, 2
), por_grupo AS (
    SELECT g.grupo_key,
           count(DISTINCT t.incidente_key)                               AS incidentes_atendidos,
           count(*)                                                      AS tramos,
           round(sum(t.horas) FILTER (WHERE t.tipo IN ('Entrada', 'Trabajo')), 1) AS horas_trabajo,
           round(coalesce(sum(t.horas) FILTER (WHERE t.tipo = 'Espera'), 0), 1)  AS horas_espera,
           round(sum(t.horas), 1)                                        AS horas_total
    FROM tramos t JOIN dw.dim_grupo g USING (grupo_key)
    GROUP BY g.grupo_key
), medianas AS (
    SELECT grupo_key, round(percentile_cont(0.5) WITHIN GROUP (ORDER BY horas)::numeric, 2) AS mediana_h_por_incidente
    FROM por_incidente GROUP BY 1
), finales AS (
    SELECT grupo_key, count(*) AS incidentes_finales,
           round(percentile_cont(0.5) WITHIN GROUP (ORDER BY horas_resolucion)::numeric, 2) AS mttr_mediana_h,
           round(100.0 * avg(cumple_sla::int), 1) AS pct_sla
    FROM dw.fact_incidente GROUP BY 1
)
SELECT row_number() OVER (ORDER BY pg.horas_total DESC)::int                   AS ranking,
       g.grupo, g.sin_asignar,
       pg.incidentes_atendidos, pg.tramos, pg.horas_trabajo, pg.horas_espera, pg.horas_total,
       round(100.0 * pg.horas_espera / nullif(pg.horas_total, 0), 1)           AS pct_espera,
       m.mediana_h_por_incidente,
       round(100.0 * pg.horas_total / sum(pg.horas_total) OVER (), 2)          AS pct_tiempo,
       round(100.0 * sum(pg.horas_total) OVER (ORDER BY pg.horas_total DESC, g.grupo)
                   / sum(pg.horas_total) OVER (), 2)                           AS pct_tiempo_acum,
       round(100.0 * row_number() OVER (ORDER BY pg.horas_total DESC, g.grupo)
                   / count(*) OVER (), 1)                                      AS pct_grupos_acum,
       coalesce(f.incidentes_finales, 0)                                       AS incidentes_finales,
       f.mttr_mediana_h, f.pct_sla
FROM por_grupo pg
JOIN dw.dim_grupo g USING (grupo_key)
JOIN medianas m USING (grupo_key)
LEFT JOIN finales f USING (grupo_key)
ORDER BY ranking;
