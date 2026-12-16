-- P4. Qué factor separa más el cumplimiento de SLA: brecha entre el mejor y el peor valor
-- con al menos 100 incidentes.
CREATE VIEW analisis.p4_resumen_factores AS
SELECT factor,
       count(*) AS valores_con_muestra,
       min(pct_sla) AS pct_sla_min,
       max(pct_sla) AS pct_sla_max,
       max(pct_sla) - min(pct_sla) AS brecha_pts
FROM analisis.p4_sla_factores
WHERE muestra_suficiente
GROUP BY factor
ORDER BY brecha_pts DESC;
