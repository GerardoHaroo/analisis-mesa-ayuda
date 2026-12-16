-- Modelo dimensional (esquema dw) construido desde clean. Documentado en docs/05_modelo.md.
-- Tres hechos en estrella: fact_incidente (1 fila por incidente), fact_tramo (1 fila por tramo
-- continuo de estado y grupo dentro de un incidente) y fact_backlog_diario (fecha x prioridad).
DROP SCHEMA IF EXISTS dw CASCADE;
CREATE SCHEMA dw;

-- ---------------------------------------------------------------- dimensiones
-- Calendario: cubre todas las fechas de los eventos.
CREATE TABLE dw.dim_fecha AS
SELECT to_char(d, 'YYYYMMDD')::int        AS fecha_key,
       d::date                            AS fecha,
       extract(year FROM d)::int          AS anio,
       extract(month FROM d)::int         AS mes,
       to_char(d, 'YYYY-MM')              AS anio_mes,
       extract(isodow FROM d)::int        AS dia_semana,
       (extract(isodow FROM d) >= 6)      AS es_fin_semana,
       to_char(d, 'IYYY-"S"IW')           AS semana_iso
FROM generate_series(
        (SELECT least(min(opened_at), min(updated_at))::date FROM clean.eventos),
        (SELECT max(updated_at)::date FROM clean.eventos),
        interval '1 day') d;
ALTER TABLE dw.dim_fecha ADD PRIMARY KEY (fecha_key);

CREATE TABLE dw.dim_hora AS
SELECT h AS hora, (h BETWEEN 8 AND 17) AS horario_laboral
FROM generate_series(0, 23) h;
ALTER TABLE dw.dim_hora ADD PRIMARY KEY (hora);

-- Prioridad: combinación impacto x urgencia (la prioridad se deriva de ambas, ver fase 4).
CREATE TABLE dw.dim_prioridad AS
SELECT row_number() OVER (ORDER BY priority, impact, urgency)::int AS prioridad_key,
       priority AS prioridad, impact AS impacto, urgency AS urgencia,
       left(priority, 1)::int AS nivel
FROM (SELECT DISTINCT priority, impact, urgency FROM clean.eventos) p;
ALTER TABLE dw.dim_prioridad ADD PRIMARY KEY (prioridad_key);
CREATE UNIQUE INDEX ON dw.dim_prioridad (impacto, urgencia);

-- Estado: tipo de etapa para agrupar el tiempo (espera externa vs. trabajo de la mesa).
CREATE TABLE dw.dim_estado (
    estado_key  int PRIMARY KEY,
    estado      text UNIQUE NOT NULL,
    tipo        text NOT NULL,
    es_espera   boolean NOT NULL
);
INSERT INTO dw.dim_estado VALUES
    (1, 'New',                'Entrada',  false),
    (2, 'Active',             'Trabajo',  false),
    (3, 'Awaiting User Info', 'Espera',   true),
    (4, 'Awaiting Vendor',    'Espera',   true),
    (5, 'Awaiting Problem',   'Espera',   true),
    (6, 'Awaiting Evidence',  'Espera',   true),
    (7, 'Resolved',           'Resuelto', false),
    (8, 'Closed',             'Cerrado',  false);

CREATE TABLE dw.dim_grupo AS
SELECT row_number() OVER (ORDER BY assignment_group)::int AS grupo_key,
       assignment_group AS grupo,
       (assignment_group = 'Sin asignar') AS sin_asignar
FROM (SELECT DISTINCT assignment_group FROM clean.eventos) g;
ALTER TABLE dw.dim_grupo ADD PRIMARY KEY (grupo_key);
CREATE UNIQUE INDEX ON dw.dim_grupo (grupo);

CREATE TABLE dw.dim_resolutor AS
SELECT row_number() OVER (ORDER BY assigned_to)::int AS resolutor_key,
       assigned_to AS resolutor
FROM (SELECT DISTINCT assigned_to FROM clean.eventos) r;
ALTER TABLE dw.dim_resolutor ADD PRIMARY KEY (resolutor_key);
CREATE UNIQUE INDEX ON dw.dim_resolutor (resolutor);

CREATE TABLE dw.dim_categoria AS
SELECT row_number() OVER (ORDER BY category, subcategory)::int AS categoria_key,
       category AS categoria, subcategory AS subcategoria
FROM (SELECT DISTINCT category, subcategory FROM clean.incidentes) c;
ALTER TABLE dw.dim_categoria ADD PRIMARY KEY (categoria_key);
CREATE UNIQUE INDEX ON dw.dim_categoria (categoria, subcategoria);

CREATE TABLE dw.dim_sintoma AS
SELECT row_number() OVER (ORDER BY symptom)::int AS sintoma_key, symptom AS sintoma
FROM (SELECT DISTINCT symptom FROM clean.incidentes) s;
ALTER TABLE dw.dim_sintoma ADD PRIMARY KEY (sintoma_key);
CREATE UNIQUE INDEX ON dw.dim_sintoma (sintoma);

CREATE TABLE dw.dim_ubicacion AS
SELECT row_number() OVER (ORDER BY location)::int AS ubicacion_key, location AS ubicacion
FROM (SELECT DISTINCT location FROM clean.incidentes) u;
ALTER TABLE dw.dim_ubicacion ADD PRIMARY KEY (ubicacion_key);
CREATE UNIQUE INDEX ON dw.dim_ubicacion (ubicacion);

CREATE TABLE dw.dim_canal AS
SELECT row_number() OVER (ORDER BY contact_type)::int AS canal_key, contact_type AS canal
FROM (SELECT DISTINCT contact_type FROM clean.incidentes) c;
ALTER TABLE dw.dim_canal ADD PRIMARY KEY (canal_key);
CREATE UNIQUE INDEX ON dw.dim_canal (canal);

-- ---------------------------------------------------------------- fact_incidente
-- Atributos finales del incidente (último evento) y sus medidas.
CREATE TABLE dw.fact_incidente AS
SELECT row_number() OVER (ORDER BY i.incidente)::int          AS incidente_key,
       i.incidente,
       to_char(i.opened_at, 'YYYYMMDD')::int                  AS fecha_apertura_key,
       extract(hour FROM i.opened_at)::int                    AS hora_apertura,
       to_char(i.resolved_at, 'YYYYMMDD')::int                AS fecha_resolucion_key,
       to_char(i.closed_at, 'YYYYMMDD')::int                  AS fecha_cierre_key,
       p.prioridad_key, g.grupo_key, r.resolutor_key, c.categoria_key,
       s.sintoma_key, u.ubicacion_key, k.canal_key,
       i.opened_at, i.resolved_at, i.closed_at,
       i.horas_resolucion,
       i.horas_cierre,
       (i.resolved_at IS NOT NULL)                            AS resuelto,
       i.made_sla                                             AS cumple_sla,
       i.reassignment_count                                   AS reasignaciones,
       i.reopen_count                                         AS reaperturas,
       i.n_eventos::int                                       AS n_eventos,
       i.n_grupos::int                                        AS n_grupos,
       i.cambio_prioridad, i.cambio_categoria,
       i.knowledge                                            AS usa_conocimiento,
       i.priority_confirmation                                AS prioridad_confirmada,
       coalesce(i.closed_code, 'Sin código')                  AS codigo_cierre,
       i.periodo_principal
FROM clean.incidentes i
JOIN dw.dim_prioridad p ON p.impacto = i.impact AND p.urgencia = i.urgency
JOIN dw.dim_grupo     g ON g.grupo = i.assignment_group
JOIN dw.dim_resolutor r ON r.resolutor = i.assigned_to
JOIN dw.dim_categoria c ON c.categoria = i.category AND c.subcategoria = i.subcategory
JOIN dw.dim_sintoma   s ON s.sintoma = i.symptom
JOIN dw.dim_ubicacion u ON u.ubicacion = i.location
JOIN dw.dim_canal     k ON k.canal = i.contact_type;
ALTER TABLE dw.fact_incidente ADD PRIMARY KEY (incidente_key);
CREATE UNIQUE INDEX ON dw.fact_incidente (incidente);

-- ---------------------------------------------------------------- fact_tramo
-- Un tramo es una racha de eventos consecutivos con el mismo estado y el mismo grupo
-- (islas sobre seq). Dura desde su primer evento hasta el primer evento del tramo siguiente.
-- El primer tramo arranca en opened_at (o antes, en los 5 casos conocidos del 29 feb).
-- El tramo Closed es el último y dura 0 horas.
CREATE TABLE dw.fact_tramo AS
WITH marcados AS (
    SELECT e.*,
           CASE WHEN estado = lag(estado) OVER w AND assignment_group = lag(assignment_group) OVER w
                THEN 0 ELSE 1 END AS nuevo
    FROM clean.eventos e
    WINDOW w AS (PARTITION BY incidente ORDER BY seq)
), islas AS (
    SELECT *, sum(nuevo) OVER (PARTITION BY incidente ORDER BY seq) AS tramo
    FROM marcados
), tramos AS (
    SELECT incidente, tramo,
           min(estado)           AS estado,
           min(assignment_group) AS grupo,
           min(seq)              AS seq_inicio,
           count(*)::int         AS n_eventos,
           min(updated_at)       AS primer_evento
    FROM islas
    GROUP BY incidente, tramo
), con_limites AS (
    SELECT t.*,
           CASE WHEN tramo = 1 THEN least(i.opened_at, primer_evento) ELSE primer_evento END AS inicio,
           coalesce(lead(primer_evento) OVER (PARTITION BY t.incidente ORDER BY tramo), primer_evento) AS fin,
           count(*) OVER (PARTITION BY t.incidente) AS n_tramos
    FROM tramos t
    JOIN clean.incidentes i ON i.incidente = t.incidente
)
SELECT f.incidente_key,
       t.tramo::int                                      AS tramo,
       es.estado_key,
       g.grupo_key,
       r.resolutor_key,
       p.prioridad_key,
       to_char(t.inicio, 'YYYYMMDD')::int                AS fecha_inicio_key,
       t.inicio, t.fin,
       round(extract(epoch FROM t.fin - t.inicio) / 3600, 2) AS horas,
       t.n_eventos,
       (t.tramo = 1)                                     AS es_primero,
       (t.tramo = t.n_tramos)                            AS es_ultimo
FROM con_limites t
JOIN clean.eventos e        ON e.incidente = t.incidente AND e.seq = t.seq_inicio
JOIN dw.fact_incidente f    ON f.incidente = t.incidente
JOIN dw.dim_estado es       ON es.estado = t.estado
JOIN dw.dim_grupo g         ON g.grupo = t.grupo
JOIN dw.dim_resolutor r     ON r.resolutor = e.assigned_to
JOIN dw.dim_prioridad p     ON p.impacto = e.impact AND p.urgencia = e.urgency;
ALTER TABLE dw.fact_tramo ADD PRIMARY KEY (incidente_key, tramo);
CREATE INDEX ON dw.fact_tramo (estado_key);
CREATE INDEX ON dw.fact_tramo (grupo_key);

-- ---------------------------------------------------------------- fact_backlog_diario
-- Por fecha y prioridad: entradas, salidas y backlog al final del día.
-- Un incidente está en backlog desde opened_at hasta resolved_at (o closed_at si nunca se resolvió).
CREATE TABLE dw.fact_backlog_diario AS
-- Como la salida nunca es anterior a la apertura, backlog = abiertos acumulados - resueltos acumulados.
WITH entradas AS (
    SELECT prioridad_key, opened_at::date AS fecha, count(*) AS n
    FROM dw.fact_incidente GROUP BY 1, 2
), salidas AS (
    SELECT prioridad_key, coalesce(resolved_at, closed_at)::date AS fecha, count(*) AS n
    FROM dw.fact_incidente GROUP BY 1, 2
), diario AS (
    SELECT d.fecha_key, d.fecha, p.prioridad_key,
           coalesce(en.n, 0)::int AS abiertos,
           coalesce(sa.n, 0)::int AS resueltos
    FROM dw.dim_fecha d
    CROSS JOIN dw.dim_prioridad p
    LEFT JOIN entradas en ON en.prioridad_key = p.prioridad_key AND en.fecha = d.fecha
    LEFT JOIN salidas  sa ON sa.prioridad_key = p.prioridad_key AND sa.fecha = d.fecha
)
SELECT fecha_key, prioridad_key, abiertos, resueltos,
       sum(abiertos - resueltos) OVER (PARTITION BY prioridad_key ORDER BY fecha)::int AS backlog_fin_dia
FROM diario;
ALTER TABLE dw.fact_backlog_diario ADD PRIMARY KEY (fecha_key, prioridad_key);

-- ---------------------------------------------------------------- llaves foráneas
ALTER TABLE dw.fact_incidente
    ADD FOREIGN KEY (fecha_apertura_key)   REFERENCES dw.dim_fecha,
    ADD FOREIGN KEY (fecha_resolucion_key) REFERENCES dw.dim_fecha,
    ADD FOREIGN KEY (fecha_cierre_key)     REFERENCES dw.dim_fecha,
    ADD FOREIGN KEY (hora_apertura)        REFERENCES dw.dim_hora,
    ADD FOREIGN KEY (prioridad_key)        REFERENCES dw.dim_prioridad,
    ADD FOREIGN KEY (grupo_key)            REFERENCES dw.dim_grupo,
    ADD FOREIGN KEY (resolutor_key)        REFERENCES dw.dim_resolutor,
    ADD FOREIGN KEY (categoria_key)        REFERENCES dw.dim_categoria,
    ADD FOREIGN KEY (sintoma_key)          REFERENCES dw.dim_sintoma,
    ADD FOREIGN KEY (ubicacion_key)        REFERENCES dw.dim_ubicacion,
    ADD FOREIGN KEY (canal_key)            REFERENCES dw.dim_canal;
ALTER TABLE dw.fact_tramo
    ADD FOREIGN KEY (incidente_key)    REFERENCES dw.fact_incidente,
    ADD FOREIGN KEY (estado_key)       REFERENCES dw.dim_estado,
    ADD FOREIGN KEY (grupo_key)        REFERENCES dw.dim_grupo,
    ADD FOREIGN KEY (resolutor_key)    REFERENCES dw.dim_resolutor,
    ADD FOREIGN KEY (prioridad_key)    REFERENCES dw.dim_prioridad,
    ADD FOREIGN KEY (fecha_inicio_key) REFERENCES dw.dim_fecha;
ALTER TABLE dw.fact_backlog_diario
    ADD FOREIGN KEY (fecha_key)     REFERENCES dw.dim_fecha,
    ADD FOREIGN KEY (prioridad_key) REFERENCES dw.dim_prioridad;
