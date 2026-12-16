# Cuellos de botella en una mesa de ayuda de TI

Análisis de punta a punta del registro de eventos de una mesa de ayuda (ServiceNow): ~141 mil eventos de ~25 mil incidentes. El objetivo es **ubicar dónde se pierde el tiempo** (etapas, grupos, reasignaciones) y por qué se incumple el SLA, y convertirlo en recomendaciones.

**Stack:** Docker · PostgreSQL 16 · SQL · Python (pandas, pm4py) · Power BI (PBIP)

> 🚧 En construcción: fases 1–3 terminadas.

## Preguntas de negocio

| # | Pregunta |
|---|---|
| P1 | ¿Cuánto tarda un incidente y en qué etapa se acumula la espera? |
| P2 | ¿Qué grupos de asignación son cuellos de botella? |
| P3 | ¿Cuánto cuestan las reasignaciones y reaperturas? |
| P4 | ¿Qué explica el incumplimiento de SLA? |
| P5 | ¿Cómo se comporta la demanda frente a la capacidad (backlog)? |

Detalle de KPIs e hipótesis: [`docs/01_negocio.md`](docs/01_negocio.md).

## Primeros hallazgos (perfilado)

- El 98 % de los incidentes se abrió entre marzo y mayo de 2016.
- Mediana de resolución: 0.92 días; p90: 15.9 días.
- Cumplimiento de SLA: 63.4 % global, pero **1.9 % en prioridad crítica y 0.5 % en alta**.
- El 45.6 % de los incidentes se reasigna al menos una vez.

Detalle y decisiones de calidad: [`docs/02_datos.md`](docs/02_datos.md).

## Fases

1. ✅ Negocio · 2. ✅ Datos y perfilado · 3. ✅ Preparación · 4. Calidad · 5. Modelo dimensional · 6. Análisis SQL · 7. Dashboard · 8. Insights · 9. Publicación

## Cómo reproducir

1. Descargar el dataset de [UCI (id 498)](https://archive.ics.uci.edu/dataset/498) y descomprimir `incident_event_log.csv` en `data/raw/`.
2. `python -m venv .venv` y `.venv/Scripts/pip install -r requirements.txt`
3. `.venv/Scripts/python src/perfilado.py`
4. `Copy-Item .env.example .env` y `docker compose up -d --wait` (carga y limpieza en PostgreSQL, puerto 5433). Detalle y validación: [`docs/03_preparacion_datos.md`](docs/03_preparacion_datos.md).

## Datos

*Incident Management Process Enriched Event Log*, UCI Machine Learning Repository, licencia CC BY 4.0. Los identificadores vienen anonimizados.
