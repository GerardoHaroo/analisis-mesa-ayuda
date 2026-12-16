-- Pruebas del esquema analisis: las vistas cuadran con el modelo dw. Una fila por prueba con OK o FALLA.
WITH k AS (
    SELECT (SELECT count(*) FROM dw.fact_incidente)::numeric                       AS inc,
           (SELECT count(*) FROM dw.fact_incidente WHERE resuelto)::numeric        AS resueltos,
           (SELECT sum(horas) FROM dw.fact_tramo t JOIN dw.dim_estado e USING (estado_key)
             WHERE e.tipo IN ('Entrada', 'Trabajo', 'Espera'))                     AS horas_atencion,
           (SELECT count(*) FROM dw.fact_incidente WHERE periodo_principal)::numeric AS inc_periodo
),
t(prueba, esperado, real) AS (
    SELECT 'P1 Total: incidentes = fact_incidente', inc, (SELECT incidentes FROM analisis.p1_resumen_tiempos WHERE prioridad = 'Total')::numeric FROM k
    UNION ALL SELECT 'P1 prioridades suman el Total', inc, (SELECT sum(incidentes) FROM analisis.p1_resumen_tiempos WHERE prioridad <> 'Total') FROM k
    UNION ALL SELECT 'P1 Total: resueltos', resueltos, (SELECT resueltos FROM analisis.p1_resumen_tiempos WHERE prioridad = 'Total')::numeric FROM k
    UNION ALL SELECT 'P1 Total: MTTR mediana = 22.10 h', 22.10, (SELECT mttr_mediana_h FROM analisis.p1_resumen_tiempos WHERE prioridad = 'Total')
    UNION ALL SELECT 'P1 Total: % SLA = 63.4', 63.4, (SELECT pct_sla FROM analisis.p1_resumen_tiempos WHERE prioridad = 'Total')
    UNION ALL SELECT 'P1 estados: horas = fact_tramo', round((SELECT sum(horas) FROM dw.fact_tramo), 0), round((SELECT sum(horas_total) FROM analisis.p1_tiempo_por_estado), 0)
    UNION ALL SELECT 'P1 estados: % tiempo suma 100', 100, (SELECT sum(pct_tiempo) FROM analisis.p1_tiempo_por_estado)
    UNION ALL SELECT 'P1 estados: tramos = fact_tramo', (SELECT count(*) FROM dw.fact_tramo)::numeric, (SELECT sum(tramos) FROM analisis.p1_tiempo_por_estado)
    UNION ALL SELECT 'P2 grupos: horas = horas de atención', round(horas_atencion, 0), round((SELECT sum(horas_total) FROM analisis.p2_grupos), 0) FROM k
    UNION ALL SELECT 'P2 grupos: incidentes finales = fact_incidente', inc, (SELECT sum(incidentes_finales) FROM analisis.p2_grupos) FROM k
    UNION ALL SELECT 'P2 grupos: Pareto llega a 100 %', 100, (SELECT max(pct_tiempo_acum) FROM analisis.p2_grupos)
    UNION ALL SELECT 'P2 grupos: un registro por grupo con tiempo', (SELECT count(DISTINCT grupo_key) FROM dw.fact_tramo t JOIN dw.dim_estado e USING (estado_key) WHERE e.tipo IN ('Entrada', 'Trabajo', 'Espera'))::numeric, (SELECT count(*) FROM analisis.p2_grupos)::numeric
    UNION ALL SELECT 'P3 reasignaciones: incidentes = total', inc, (SELECT sum(incidentes) FROM analisis.p3_reasignaciones) FROM k
    UNION ALL SELECT 'P3 reasignaciones: horas = suma de horas_resolucion', round((SELECT sum(horas_resolucion) FROM dw.fact_incidente), 0), round((SELECT sum(horas_resolucion_total) FROM analisis.p3_reasignaciones), 0)
    UNION ALL SELECT 'P3 reaperturas: incidentes = total', inc, (SELECT sum(incidentes) FROM analisis.p3_reaperturas) FROM k
    UNION ALL SELECT 'P3 reaperturas: reabiertos = 275', 275, (SELECT incidentes FROM analisis.p3_reaperturas WHERE reabierto)::numeric
    UNION ALL SELECT 'P4 factores: cada factor suma el total (8 factores)', 8, (SELECT count(*) FROM (SELECT factor FROM analisis.p4_sla_factores GROUP BY 1 HAVING sum(incidentes) = (SELECT inc FROM k)) x)::numeric
    UNION ALL SELECT 'P4 resumen: un registro por factor', 8, (SELECT count(*) FROM analisis.p4_resumen_factores)::numeric
    UNION ALL SELECT 'P5 demanda: incidentes = periodo principal', inc_periodo, (SELECT sum(incidentes) FROM analisis.p5_demanda_dia_hora) FROM k
    UNION ALL SELECT 'P5 demanda: 7 días x 24 horas', 168, (SELECT count(*) FROM analisis.p5_demanda_dia_hora)::numeric
    UNION ALL SELECT 'P5 backlog: 92 días de mar-may', 92, (SELECT count(*) FROM analisis.p5_backlog_diario)::numeric
    UNION ALL SELECT 'P5 backlog: abiertos = abiertos de dw en el periodo', (SELECT sum(abiertos) FROM dw.fact_backlog_diario WHERE fecha_key BETWEEN 20160301 AND 20160531)::numeric, (SELECT sum(abiertos) FROM analisis.p5_backlog_diario)
    UNION ALL SELECT 'P5 día de semana: días = días de backlog', 92, (SELECT sum(dias) FROM analisis.p5_dia_semana)
)
SELECT prueba, esperado, real,
       CASE WHEN round(esperado, 2) = round(real, 2) THEN 'OK' ELSE 'FALLA' END AS resultado
FROM t;
