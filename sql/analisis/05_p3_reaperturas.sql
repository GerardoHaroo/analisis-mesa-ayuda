-- P3. Costo de las reaperturas: incidentes reabiertos frente a los que no.
CREATE VIEW analisis.p3_reaperturas AS
SELECT (reaperturas > 0) AS reabierto,
       count(*) AS incidentes,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_incidentes,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY horas_resolucion)::numeric, 2) AS mttr_mediana_h,
       round(percentile_cont(0.9) WITHIN GROUP (ORDER BY horas_resolucion)::numeric, 2) AS mttr_p90_h,
       round(avg(n_eventos), 1) AS eventos_promedio,
       round(100.0 * avg(cumple_sla::int), 1) AS pct_sla
FROM dw.fact_incidente
GROUP BY 1
ORDER BY 1;
