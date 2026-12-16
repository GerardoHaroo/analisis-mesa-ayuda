-- P5. Entradas, salidas y backlog por día en el periodo principal (mar-may 2016).
CREATE VIEW analisis.p5_backlog_diario AS
SELECT d.fecha, d.dia_semana,
       (ARRAY['Lun','Mar','Mié','Jue','Vie','Sáb','Dom'])[d.dia_semana] AS dia,
       sum(b.abiertos)::int                                     AS abiertos,
       sum(b.resueltos)::int                                    AS resueltos,
       sum(b.abiertos - b.resueltos)::int                       AS neto,
       sum(b.backlog_fin_dia)::int                              AS backlog_fin_dia,
       sum(b.backlog_fin_dia) FILTER (WHERE p.nivel <= 2)::int  AS backlog_critico_alto
FROM dw.fact_backlog_diario b
JOIN dw.dim_fecha d USING (fecha_key)
JOIN dw.dim_prioridad p USING (prioridad_key)
WHERE d.fecha BETWEEN '2016-03-01' AND '2016-05-31'
GROUP BY d.fecha, d.dia_semana
ORDER BY d.fecha;
