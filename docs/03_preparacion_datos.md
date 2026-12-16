# 03 · Preparación de datos

El CSV se carga tal cual en el esquema `raw` de PostgreSQL 16 (Docker), todo como texto. La limpieza crea el esquema `clean` con tipos reales y las reglas definidas en [`02_datos.md`](02_datos.md).

## Requisitos
- Docker Desktop.
- `incident_event_log.csv` en `data/raw/` (ver README).

## Levantar y cargar
```powershell
Copy-Item .env.example .env    # solo la primera vez; ajustar la contraseña
docker compose up -d --wait
```
La base queda en el puerto **5433** (para no chocar con otros proyectos en 5432). Al crearse, PostgreSQL ejecuta en orden `sql/staging/`:

1. `01_esquema_raw.sql`: esquema `raw` y tabla `raw.incident_event_log` (36 columnas texto).
2. `02_carga_raw.sql`: `COPY` del CSV desde `data/raw/` (montado de solo lectura).
3. `03_limpieza.sql`: esquema `clean` con dos tablas.

## Tablas resultantes

| Tabla | Grano | Filas | Contenido |
|---|---|---:|---|
| `clean.eventos` | Una actualización de un incidente | 141,707 | Tipos reales, `?` → NULL, `seq` = orden cronológico dentro del incidente (PK `incidente, seq`) |
| `clean.incidentes` | Un incidente | 24,918 | Atributos del último evento + métricas: `horas_resolucion`, `horas_cierre`, `n_eventos`, `n_grupos`, `cambio_prioridad`, `cambio_categoria`, `periodo_principal` |

## Reglas aplicadas

| Regla | Efecto |
|---|---|
| Eliminar eventos con estado `-100` | −5 eventos (INC0028089, INC0030413) |
| `?` → NULL; etiquetas "Sin asignar", "Sin resolutor", "Sin síntoma", "Sin categoría", "Sin ubicación" | Las esperas sin grupo quedan visibles como tal |
| Fechas `d/m/aaaa HH:MM` → `timestamp` | 0 fechas sin parsear |
| Orden de eventos por `updated_at` y luego `sys_mod_count` | 5 incidentes del 29 feb 2016 traen el contador repetido o desfasado; ordenar por fecha evita duraciones negativas |
| Atributos del incidente = último evento | Prioridad, categoría, SLA y contadores cambian durante la vida del incidente |
| `horas_resolucion = resolved_at − opened_at` | NULL en 1,556 incidentes sin `resolved_at` |
| `periodo_principal` = abierto entre 1 mar y 31 may 2016 | 24,437 incidentes (98.1 %) |
| Columnas descartadas | `cmdb_ci`, `problem_id`, `rfc`, `vendor`, `caused_by` (>98 % nulos), `sys_created_*` (37.5 % nulos), `notify` (constante) |

## Validar
```powershell
Get-Content tests\validar_conteos.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda
```
Los 11 chequeos deben decir `OK` (conteos de raw y clean, orden cronológico, fechas, estado final `Closed`, coherencia de fechas, faltantes conocidos y periodo principal).

## Recrear la base desde cero
```powershell
docker compose down -v; docker compose up -d --wait
```
