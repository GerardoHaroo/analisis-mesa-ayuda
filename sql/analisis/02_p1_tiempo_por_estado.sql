-- P1. Dónde se acumula el tiempo: horas por estado a partir de fact_tramo.
-- pct_tiempo excluye Resolved (espera del cierre automático, ~5 días) y Closed.
CREATE VIEW analisis.p1_tiempo_por_estado AS
SELECT e.estado_key AS orden, e.estado, e.tipo,
       count(*)                                  AS tramos,
       count(DISTINCT t.incidente_key)           AS incidentes,
       round(sum(t.horas), 1)                    AS horas_total,
       CASE WHEN e.tipo IN ('Resuelto', 'Cerrado') THEN NULL
            ELSE round(100.0 * sum(t.horas) / sum(sum(t.horas)) FILTER (WHERE e.tipo NOT IN ('Resuelto', 'Cerrado')) OVER (), 1)
       END                                       AS pct_tiempo,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY t.horas)::numeric, 2) AS mediana_h,
       round(percentile_cont(0.9) WITHIN GROUP (ORDER BY t.horas)::numeric, 2) AS p90_h
FROM dw.fact_tramo t
JOIN dw.dim_estado e USING (estado_key)
GROUP BY e.estado_key, e.estado, e.tipo
ORDER BY e.estado_key;
