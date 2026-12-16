-- Limpieza: crea el esquema clean a partir de raw (tipos reales y reglas de calidad).
-- raw no se modifica. Reglas: docs/02_datos.md (tabla "Problemas de calidad").
DROP SCHEMA IF EXISTS clean CASCADE;
CREATE SCHEMA clean;

-- '?' → NULL
CREATE FUNCTION clean.nz(v text) RETURNS text
LANGUAGE sql IMMUTABLE AS $$ SELECT NULLIF(trim(v), '?') $$;

-- Fecha d/m/aaaa HH:MM → timestamp
CREATE FUNCTION clean.ts(v text) RETURNS timestamp
LANGUAGE sql IMMUTABLE AS $$ SELECT to_timestamp(clean.nz(v), 'DD/MM/YYYY HH24:MI')::timestamp $$;

-- Eventos: una fila por actualización del incidente.
-- Se eliminan los 5 eventos con estado inválido '-100'.
-- Se descartan columnas casi vacías (cmdb_ci, problem_id, rfc, vendor, caused_by),
-- sys_created_* (37.5 % nulos; opened_at está completo) y notify (constante).
CREATE TABLE clean.eventos AS
SELECT number                               AS incidente,
       sys_mod_count::int                   AS sys_mod_count,
       -- Orden cronológico: 5 incidentes del 29 feb 2016 traen sys_mod_count repetido
       -- o fuera de orden respecto a la fecha; la fecha manda para no generar duraciones negativas.
       row_number() OVER (PARTITION BY number
                          ORDER BY clean.ts(sys_updated_at), sys_mod_count::int) AS seq,
       incident_state                       AS estado,
       active::boolean                      AS activo,
       reassignment_count::int              AS reassignment_count,
       reopen_count::int                    AS reopen_count,
       made_sla::boolean                    AS made_sla,
       clean.nz(caller_id)                  AS caller_id,
       clean.nz(opened_by)                  AS opened_by,
       clean.ts(opened_at)                  AS opened_at,
       clean.nz(sys_updated_by)             AS updated_by,
       clean.ts(sys_updated_at)             AS updated_at,
       contact_type,
       clean.nz(location)                   AS location,
       clean.nz(category)                   AS category,
       clean.nz(subcategory)                AS subcategory,
       COALESCE(clean.nz(u_symptom), 'Sin síntoma')          AS symptom,
       impact, urgency, priority,
       COALESCE(clean.nz(assignment_group), 'Sin asignar')   AS assignment_group,
       COALESCE(clean.nz(assigned_to), 'Sin resolutor')      AS assigned_to,
       knowledge::boolean                   AS knowledge,
       u_priority_confirmation::boolean     AS priority_confirmation,
       clean.nz(closed_code)                AS closed_code,
       clean.nz(resolved_by)                AS resolved_by,
       clean.ts(resolved_at)                AS resolved_at,
       clean.ts(closed_at)                  AS closed_at
FROM raw.incident_event_log
WHERE incident_state <> '-100';

ALTER TABLE clean.eventos ADD PRIMARY KEY (incidente, seq);

-- Incidentes: una fila por incidente con los atributos del último evento
-- (prioridad, categoría, SLA y contadores pueden cambiar durante la vida del incidente).
CREATE TABLE clean.incidentes AS
WITH ult AS (
    SELECT DISTINCT ON (incidente) *
    FROM clean.eventos
    ORDER BY incidente, seq DESC
), agg AS (
    SELECT incidente,
           count(*)                              AS n_eventos,
           count(DISTINCT assignment_group) FILTER (WHERE assignment_group <> 'Sin asignar') AS n_grupos,
           count(DISTINCT priority) > 1          AS cambio_prioridad,
           count(DISTINCT category) > 1          AS cambio_categoria
    FROM clean.eventos
    GROUP BY incidente
)
SELECT u.incidente,
       u.opened_at, u.resolved_at, u.closed_at,
       round((extract(epoch FROM u.resolved_at - u.opened_at) / 3600)::numeric, 2) AS horas_resolucion,
       round((extract(epoch FROM u.closed_at - u.resolved_at) / 3600)::numeric, 2) AS horas_cierre,
       u.made_sla, u.reassignment_count, u.reopen_count, u.sys_mod_count,
       a.n_eventos, a.n_grupos, a.cambio_prioridad, a.cambio_categoria,
       u.priority, u.impact, u.urgency, u.contact_type,
       COALESCE(u.category, 'Sin categoría')    AS category,
       COALESCE(u.subcategory, 'Sin subcategoría') AS subcategory,
       u.symptom,
       COALESCE(u.location, 'Sin ubicación')    AS location,
       u.caller_id, u.opened_by,
       u.assignment_group, u.assigned_to, u.resolved_by, u.closed_code,
       u.knowledge, u.priority_confirmation,
       -- 98 % de los incidentes se abrió en mar–may 2016 (ver docs/02_datos.md)
       u.opened_at >= '2016-03-01' AND u.opened_at < '2016-06-01' AS periodo_principal
FROM ult u
JOIN agg a USING (incidente);

ALTER TABLE clean.incidentes ADD PRIMARY KEY (incidente);
