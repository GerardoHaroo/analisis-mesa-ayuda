-- P4. Cumplimiento de SLA por factor, en formato largo (factor, valor).
-- Cada factor reparte todos los incidentes, así que la suma de incidentes por factor es el total.
CREATE VIEW analisis.p4_sla_factores AS
WITH base AS (
    SELECT f.*, p.prioridad, k.canal, c.categoria, g.grupo
    FROM dw.fact_incidente f
    JOIN dw.dim_prioridad p USING (prioridad_key)
    JOIN dw.dim_canal k     USING (canal_key)
    JOIN dw.dim_categoria c USING (categoria_key)
    JOIN dw.dim_grupo g     USING (grupo_key)
), largo AS (
              SELECT 'Prioridad' AS factor, prioridad AS valor, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Canal', canal, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Categoría', categoria, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Grupo final', grupo, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Reasignado', CASE WHEN reasignaciones > 0 THEN 'Sí' ELSE 'No' END, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Varios grupos', CASE WHEN n_grupos > 1 THEN 'Sí' ELSE 'No' END, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Cambio de prioridad', CASE WHEN cambio_prioridad THEN 'Sí' ELSE 'No' END, cumple_sla, horas_resolucion FROM base
    UNION ALL SELECT 'Usa base de conocimiento', CASE WHEN usa_conocimiento THEN 'Sí' ELSE 'No' END, cumple_sla, horas_resolucion FROM base
)
SELECT factor, valor,
       count(*) AS incidentes,
       round(100.0 * avg(cumple_sla::int), 1) AS pct_sla,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY horas_resolucion)::numeric, 2) AS mttr_mediana_h,
       (count(*) >= 100) AS muestra_suficiente
FROM largo
GROUP BY factor, valor
ORDER BY factor, incidentes DESC;
