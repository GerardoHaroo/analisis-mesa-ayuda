-- Pruebas del modelo dimensional (esquema dw). Todas las filas deben decir OK.
-- Grupo "volumen": filas por tabla. Grupo "integridad": llaves y cobertura de dimensiones.
-- Grupo "tramos": reglas de fact_tramo. Grupo "backlog": reglas de fact_backlog_diario.
-- Grupo "conocido": casos del origen que se conservan a propósito (ver docs/05_modelo.md).
SELECT grupo, prueba, esperado, real,
       CASE WHEN esperado = real THEN 'OK' ELSE 'FALLA' END AS resultado
FROM (
    -- volumen
    SELECT 'volumen' grupo, 'fact_incidente = clean.incidentes' prueba,
           (SELECT count(*) FROM clean.incidentes) esperado, (SELECT count(*) FROM dw.fact_incidente) real
    UNION ALL SELECT 'volumen', 'fact_tramo', 109515, (SELECT count(*) FROM dw.fact_tramo)
    UNION ALL SELECT 'volumen', 'fact_backlog_diario = fechas x prioridades',
           (SELECT count(*) FROM dw.dim_fecha) * (SELECT count(*) FROM dw.dim_prioridad), (SELECT count(*) FROM dw.fact_backlog_diario)
    UNION ALL SELECT 'volumen', 'dim_prioridad (combinaciones impacto x urgencia)', 8, (SELECT count(*) FROM dw.dim_prioridad)
    UNION ALL SELECT 'volumen', 'dim_estado', 8, (SELECT count(*) FROM dw.dim_estado)
    UNION ALL SELECT 'volumen', 'dim_grupo = grupos distintos en clean.eventos',
           (SELECT count(DISTINCT assignment_group) FROM clean.eventos), (SELECT count(*) FROM dw.dim_grupo)

    -- integridad
    UNION ALL SELECT 'integridad', 'incidentes sin tramos', 0,
           (SELECT count(*) FROM dw.fact_incidente f WHERE NOT EXISTS (SELECT 1 FROM dw.fact_tramo t WHERE t.incidente_key = f.incidente_key))
    UNION ALL SELECT 'integridad', 'eventos de clean repartidos en tramos', (SELECT count(*) FROM clean.eventos), (SELECT sum(n_eventos) FROM dw.fact_tramo)
    UNION ALL SELECT 'integridad', 'n_eventos de fact_incidente = suma de sus tramos', 0,
           (SELECT count(*) FROM dw.fact_incidente f WHERE n_eventos <> (SELECT sum(n_eventos) FROM dw.fact_tramo t WHERE t.incidente_key = f.incidente_key))
    UNION ALL SELECT 'integridad', 'fecha de resolución sin fecha en dim_fecha (incidentes resueltos)', 0,
           (SELECT count(*) FROM dw.fact_incidente WHERE resuelto AND fecha_resolucion_key IS NULL)
    UNION ALL SELECT 'integridad', 'medidas iguales a clean (horas, SLA, reasignaciones, reaperturas)', 0,
           (SELECT count(*) FROM dw.fact_incidente f JOIN clean.incidentes i USING (incidente)
             WHERE f.horas_resolucion IS DISTINCT FROM i.horas_resolucion OR f.cumple_sla <> i.made_sla
                OR f.reasignaciones <> i.reassignment_count OR f.reaperturas <> i.reopen_count)

    -- tramos
    UNION ALL SELECT 'tramos', 'tramo no numerado de 1 a n', 0,
           (SELECT count(*) FROM (SELECT incidente_key FROM dw.fact_tramo GROUP BY 1 HAVING min(tramo) <> 1 OR max(tramo) <> count(*)) x)
    UNION ALL SELECT 'tramos', 'incidentes sin exactamente un primero y un último', 0,
           (SELECT count(*) FROM (SELECT incidente_key FROM dw.fact_tramo GROUP BY 1
                                  HAVING count(*) FILTER (WHERE es_primero) <> 1 OR count(*) FILTER (WHERE es_ultimo) <> 1) x)
    UNION ALL SELECT 'tramos', 'último tramo distinto de Closed', 0,
           (SELECT count(*) FROM dw.fact_tramo t JOIN dw.dim_estado e USING (estado_key) WHERE es_ultimo AND e.estado <> 'Closed')
    UNION ALL SELECT 'tramos', 'tramos consecutivos con mismo estado y grupo', 0,
           (SELECT count(*) FROM dw.fact_tramo a JOIN dw.fact_tramo b ON b.incidente_key = a.incidente_key AND b.tramo = a.tramo + 1
             WHERE a.estado_key = b.estado_key AND a.grupo_key = b.grupo_key)
    UNION ALL SELECT 'tramos', 'fin de un tramo distinto del inicio del siguiente', 0,
           (SELECT count(*) FROM dw.fact_tramo a JOIN dw.fact_tramo b ON b.incidente_key = a.incidente_key AND b.tramo = a.tramo + 1
             WHERE a.fin <> b.inicio)
    UNION ALL SELECT 'tramos', 'horas negativas', 0, (SELECT count(*) FROM dw.fact_tramo WHERE horas < 0)
    UNION ALL SELECT 'tramos', 'último tramo con horas distintas de 0', 0, (SELECT count(*) FROM dw.fact_tramo WHERE es_ultimo AND horas <> 0)
    UNION ALL SELECT 'tramos', 'suma de horas distinta de la duración total (tolerancia 0.1 h)', 0,
           (SELECT count(*) FROM (SELECT sum(horas) s, extract(epoch FROM max(fin) - min(inicio)) / 3600 tot
                                  FROM dw.fact_tramo GROUP BY incidente_key) x WHERE abs(s - tot) > 0.1)

    -- backlog
    UNION ALL SELECT 'backlog', 'abiertos totales = incidentes', (SELECT count(*) FROM dw.fact_incidente), (SELECT sum(abiertos) FROM dw.fact_backlog_diario)
    UNION ALL SELECT 'backlog', 'resueltos totales = incidentes', (SELECT count(*) FROM dw.fact_incidente), (SELECT sum(resueltos) FROM dw.fact_backlog_diario)
    UNION ALL SELECT 'backlog', 'backlog negativo', 0, (SELECT count(*) FROM dw.fact_backlog_diario WHERE backlog_fin_dia < 0)
    UNION ALL SELECT 'backlog', 'backlog distinto de 0 en el último día', 0,
           (SELECT count(*) FROM dw.fact_backlog_diario WHERE fecha_key = (SELECT max(fecha_key) FROM dw.dim_fecha) AND backlog_fin_dia <> 0)
    UNION ALL SELECT 'backlog', 'backlog de un día distinto del conteo directo (15 abr 2016)', 0,
           (SELECT abs((SELECT sum(backlog_fin_dia) FROM dw.fact_backlog_diario WHERE fecha_key = 20160415)
                     - (SELECT count(*) FROM dw.fact_incidente WHERE opened_at < '2016-04-16'
                                                               AND coalesce(resolved_at, closed_at) >= '2016-04-16')))

    -- conocido
    UNION ALL SELECT 'conocido', 'primer tramo que arranca antes de opened_at (29 feb 2016)', 5,
           (SELECT count(*) FROM dw.fact_tramo t JOIN dw.fact_incidente f USING (incidente_key) WHERE es_primero AND t.inicio <> f.opened_at)
    UNION ALL SELECT 'conocido', 'último tramo con varios eventos Closed (fin < closed_at)', 45,
           (SELECT count(*) FROM dw.fact_tramo t JOIN dw.fact_incidente f USING (incidente_key) WHERE es_ultimo AND t.fin <> f.closed_at)
    UNION ALL SELECT 'conocido', 'tramos Closed intermedios (reabiertos tras cerrar)', 12,
           (SELECT count(*) FROM dw.fact_tramo t JOIN dw.dim_estado e USING (estado_key) WHERE NOT es_ultimo AND e.estado = 'Closed')
    UNION ALL SELECT 'conocido', 'resolved_at distinto del inicio del último tramo Resolved', 505,
           (SELECT count(*) FROM dw.fact_incidente f WHERE resuelto
               AND resolved_at <> (SELECT max(inicio) FROM dw.fact_tramo t WHERE t.incidente_key = f.incidente_key AND estado_key = 7))
) t;
