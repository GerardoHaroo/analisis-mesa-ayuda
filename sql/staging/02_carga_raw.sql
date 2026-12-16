-- Carga desde /data/raw (montado de solo lectura en el contenedor).
COPY raw.incident_event_log
FROM '/data/raw/incident_event_log.csv'
WITH (FORMAT csv, HEADER true, ENCODING 'UTF8');
