-- Validación de la carga y la limpieza (todas las filas deben decir OK).
SELECT chequeo, esperado, real,
       CASE WHEN esperado = real THEN 'OK' ELSE 'FALLA' END AS resultado
FROM (
    SELECT 'raw: eventos' AS chequeo, 141712 AS esperado,
           (SELECT count(*) FROM raw.incident_event_log)::int AS real
    UNION ALL SELECT 'raw: incidentes', 24918,
           (SELECT count(DISTINCT number) FROM raw.incident_event_log)::int
    UNION ALL SELECT 'clean: eventos (sin -100)', 141707,
           (SELECT count(*) FROM clean.eventos)::int
    UNION ALL SELECT 'clean: incidentes', 24918,
           (SELECT count(*) FROM clean.incidentes)::int
    UNION ALL SELECT 'clean: sys_mod_count repetido (conocido)', 5,
           (SELECT count(*) FROM (SELECT incidente, sys_mod_count FROM clean.eventos
                                  GROUP BY 1, 2 HAVING count(*) > 1) d)::int
    UNION ALL SELECT 'clean: eventos fuera de orden cronológico', 0,
           (SELECT count(*) FROM (SELECT updated_at < lag(updated_at)
                                         OVER (PARTITION BY incidente ORDER BY seq) AS dec
                                  FROM clean.eventos) x WHERE dec)::int
    UNION ALL SELECT 'clean: fechas sin parsear', 0,
           (SELECT count(*) FROM raw.incident_event_log r
             WHERE clean.ts(r.opened_at) IS NULL OR clean.ts(r.sys_updated_at) IS NULL)::int
    UNION ALL SELECT 'clean: estado final distinto de Closed', 0,
           (SELECT count(*) FROM clean.eventos e
             WHERE e.seq = (SELECT max(seq) FROM clean.eventos x WHERE x.incidente = e.incidente)
               AND e.estado <> 'Closed')::int
    UNION ALL SELECT 'clean: resuelto antes de abrir', 0,
           (SELECT count(*) FROM clean.incidentes WHERE resolved_at < opened_at)::int
    UNION ALL SELECT 'clean: cerrados sin resolved_at', 1556,
           (SELECT count(*) FROM clean.incidentes WHERE resolved_at IS NULL)::int
    UNION ALL SELECT 'clean: incidentes periodo mar-may 2016', 24437,
           (SELECT count(*) FROM clean.incidentes WHERE periodo_principal)::int
) c;
