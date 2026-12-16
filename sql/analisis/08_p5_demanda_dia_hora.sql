-- P5. Demanda por día de la semana y hora de apertura (periodo principal mar-may 2016).
-- promedio_por_dia divide entre el número de días de ese tipo en el periodo.
CREATE VIEW analisis.p5_demanda_dia_hora AS
WITH dias AS (
    SELECT dia_semana, count(*) AS n_dias
    FROM dw.dim_fecha WHERE fecha BETWEEN '2016-03-01' AND '2016-05-31'
    GROUP BY 1
), aperturas AS (
    SELECT d.dia_semana, f.hora_apertura AS hora, count(*) AS incidentes
    FROM dw.fact_incidente f JOIN dw.dim_fecha d ON d.fecha_key = f.fecha_apertura_key
    WHERE f.periodo_principal
    GROUP BY 1, 2
)
SELECT ds.dia_semana,
       (ARRAY['Lun','Mar','Mié','Jue','Vie','Sáb','Dom'])[ds.dia_semana] AS dia,
       h.hora,
       coalesce(a.incidentes, 0) AS incidentes,
       round(coalesce(a.incidentes, 0)::numeric / ds.n_dias, 2) AS promedio_por_dia
FROM dias ds
CROSS JOIN dw.dim_hora h
LEFT JOIN aperturas a ON a.dia_semana = ds.dia_semana AND a.hora = h.hora
ORDER BY ds.dia_semana, h.hora;
