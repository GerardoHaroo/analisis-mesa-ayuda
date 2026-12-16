-- P5. Patrón semanal: promedios diarios de entradas, salidas, neto y backlog.
CREATE VIEW analisis.p5_dia_semana AS
SELECT dia_semana, dia,
       count(*)                       AS dias,
       round(avg(abiertos), 1)        AS abiertos_prom,
       round(avg(resueltos), 1)       AS resueltos_prom,
       round(avg(neto), 1)            AS neto_prom,
       round(avg(backlog_fin_dia), 0) AS backlog_prom
FROM analisis.p5_backlog_diario
GROUP BY dia_semana, dia
ORDER BY dia_semana;
