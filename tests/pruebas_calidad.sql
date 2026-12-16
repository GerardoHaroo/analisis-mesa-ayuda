-- Pruebas de calidad sobre el esquema clean.
-- Cada fila: grupo, prueba, valor esperado, valor real y resultado (OK / FALLA).
-- Grupo "integridad": llaves y relación eventos-incidentes.
-- Grupo "dominio": valores válidos de cada campo categórico.
-- Grupo "consistencia": fechas, contadores y reglas de negocio.
-- Grupo "conocido": casos del origen que se conservan a propósito (ver docs/04_calidad.md).
SELECT grupo, prueba, esperado, real,
       CASE WHEN esperado = real THEN 'OK' ELSE 'FALLA' END AS resultado
FROM (
    -- integridad
    SELECT 'integridad' grupo, 'incidentes.incidente nulo o duplicado' prueba, 0::bigint esperado,
           (SELECT count(*) - count(DISTINCT incidente) + count(*) FILTER (WHERE incidente IS NULL) FROM clean.incidentes) real
    UNION ALL SELECT 'integridad', 'eventos (incidente, seq) duplicado',
           0, (SELECT count(*) - count(DISTINCT (incidente, seq)) FROM clean.eventos)
    UNION ALL SELECT 'integridad', 'número de incidente con formato distinto a INC + 7 dígitos',
           0, (SELECT count(*) FROM clean.incidentes WHERE incidente !~ '^INC[0-9]{7}$')
    UNION ALL SELECT 'integridad', 'eventos sin incidente',
           0, (SELECT count(*) FROM clean.eventos e WHERE NOT EXISTS (SELECT 1 FROM clean.incidentes i WHERE i.incidente = e.incidente))
    UNION ALL SELECT 'integridad', 'seq con huecos (no va de 1 a n)',
           0, (SELECT count(*) FROM (SELECT incidente FROM clean.eventos GROUP BY 1 HAVING max(seq) <> count(*) OR min(seq) <> 1) x)
    UNION ALL SELECT 'integridad', 'n_eventos distinto del conteo en eventos',
           0, (SELECT count(*) FROM clean.incidentes i WHERE n_eventos <> (SELECT count(*) FROM clean.eventos e WHERE e.incidente = i.incidente))

    -- dominio
    UNION ALL SELECT 'dominio', 'estado fuera de los 8 valores',
           0, (SELECT count(*) FROM clean.eventos WHERE estado NOT IN ('New','Active','Awaiting User Info','Awaiting Vendor','Awaiting Problem','Awaiting Evidence','Resolved','Closed'))
    UNION ALL SELECT 'dominio', 'priority fuera de 1-Critical a 4-Low',
           0, (SELECT count(*) FROM clean.eventos WHERE priority NOT IN ('1 - Critical','2 - High','3 - Moderate','4 - Low'))
    UNION ALL SELECT 'dominio', 'impact o urgency fuera de 1-High a 3-Low',
           0, (SELECT count(*) FROM clean.eventos WHERE impact NOT IN ('1 - High','2 - Medium','3 - Low') OR urgency NOT IN ('1 - High','2 - Medium','3 - Low'))
    UNION ALL SELECT 'dominio', 'contact_type fuera de los 5 canales',
           0, (SELECT count(*) FROM clean.eventos WHERE contact_type NOT IN ('Phone','Email','Self service','IVR','Direct opening'))
    UNION ALL SELECT 'dominio', 'closed_code fuera de code 1 a code 17',
           0, (SELECT count(*) FROM clean.incidentes WHERE closed_code !~ '^code ([1-9]|1[0-7])$')
    UNION ALL SELECT 'dominio', 'booleanos nulos (activo, made_sla, knowledge, priority_confirmation)',
           0, (SELECT count(*) FROM clean.eventos WHERE activo IS NULL OR made_sla IS NULL OR knowledge IS NULL OR priority_confirmation IS NULL)
    UNION ALL SELECT 'dominio', 'contadores negativos o nulos',
           0, (SELECT count(*) FROM clean.eventos WHERE coalesce(sys_mod_count, -1) < 0 OR coalesce(reassignment_count, -1) < 0 OR coalesce(reopen_count, -1) < 0)
    UNION ALL SELECT 'dominio', 'nulos en columnas con etiqueta "Sin ..."',
           0, (SELECT count(*) FROM clean.incidentes WHERE assignment_group IS NULL OR assigned_to IS NULL OR symptom IS NULL OR category IS NULL OR subcategory IS NULL OR location IS NULL)

    -- consistencia
    UNION ALL SELECT 'consistencia', 'priority no sigue la matriz impacto x urgencia',
           0, (SELECT count(*) FROM clean.eventos WHERE priority <> CASE left(impact, 1) || left(urgency, 1)
                   WHEN '11' THEN '1 - Critical'
                   WHEN '12' THEN '2 - High'     WHEN '21' THEN '2 - High'
                   WHEN '13' THEN '3 - Moderate' WHEN '22' THEN '3 - Moderate' WHEN '31' THEN '3 - Moderate'
                   ELSE '4 - Low' END)
    UNION ALL SELECT 'consistencia', 'horas_resolucion o horas_cierre negativas',
           0, (SELECT count(*) FROM clean.incidentes WHERE horas_resolucion < 0 OR horas_cierre < 0)
    UNION ALL SELECT 'consistencia', 'cerrado antes de resolver',
           0, (SELECT count(*) FROM clean.incidentes WHERE closed_at < resolved_at)
    UNION ALL SELECT 'consistencia', 'closed_at distinto del último updated_at',
           0, (SELECT count(*) FROM clean.incidentes i JOIN clean.eventos e ON e.incidente = i.incidente AND e.seq = i.n_eventos WHERE i.closed_at <> e.updated_at)
    UNION ALL SELECT 'consistencia', 'contadores que disminuyen entre eventos',
           0, (SELECT count(*) FROM (SELECT reassignment_count < lag(reassignment_count) OVER w a, reopen_count < lag(reopen_count) OVER w b
                                     FROM clean.eventos WINDOW w AS (PARTITION BY incidente ORDER BY seq)) x WHERE a OR b)
    UNION ALL SELECT 'consistencia', 'incidente activo en su último evento',
           0, (SELECT count(*) FROM clean.incidentes i JOIN clean.eventos e ON e.incidente = i.incidente AND e.seq = i.n_eventos WHERE e.activo)
    UNION ALL SELECT 'consistencia', 'horas_resolucion distinta de resolved_at - opened_at',
           0, (SELECT count(*) FROM clean.incidentes WHERE abs(horas_resolucion - extract(epoch FROM resolved_at - opened_at) / 3600) > 0.01)

    -- conocido: casos del origen que se conservan
    UNION ALL SELECT 'conocido', 'primer evento anterior a opened_at (29 feb 2016)', 5, (SELECT count(*) FROM clean.eventos WHERE updated_at < opened_at)
    UNION ALL SELECT 'conocido', 'incidentes sin resolved_at', 1556, (SELECT count(*) FROM clean.incidentes WHERE resolved_at IS NULL)
    UNION ALL SELECT 'conocido', 'incidentes sin closed_code', 107, (SELECT count(*) FROM clean.incidentes WHERE closed_code IS NULL)
    UNION ALL SELECT 'conocido', 'incidentes sin resolved_by', 99, (SELECT count(*) FROM clean.incidentes WHERE resolved_by IS NULL)
    UNION ALL SELECT 'conocido', 'incidentes sin opened_by', 714, (SELECT count(*) FROM clean.incidentes WHERE opened_by IS NULL)
    UNION ALL SELECT 'conocido', 'incidentes sin caller_id', 3, (SELECT count(*) FROM clean.incidentes WHERE caller_id IS NULL)
    UNION ALL SELECT 'conocido', 'incidentes con grupo final "Sin asignar"', 2157, (SELECT count(*) FROM clean.incidentes WHERE assignment_group = 'Sin asignar')
    UNION ALL SELECT 'conocido', 'incidentes con resolutor final "Sin resolutor"', 725, (SELECT count(*) FROM clean.incidentes WHERE assigned_to = 'Sin resolutor')
    UNION ALL SELECT 'conocido', 'incidentes con "Sin síntoma"', 5839, (SELECT count(*) FROM clean.incidentes WHERE symptom = 'Sin síntoma')
    UNION ALL SELECT 'conocido', 'incidentes abiertos fuera de mar-may 2016', 481, (SELECT count(*) FROM clean.incidentes WHERE NOT periodo_principal)
    UNION ALL SELECT 'conocido', 'resolución mayor a 90 días (cola larga)', 335, (SELECT count(*) FROM clean.incidentes WHERE horas_resolucion > 90 * 24)
) t;
