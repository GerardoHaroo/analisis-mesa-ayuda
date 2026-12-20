# Cuellos de botella en una mesa de ayuda de TI

Análisis de punta a punta del registro de eventos de una mesa de ayuda (ServiceNow): ~141 mil eventos de ~25 mil incidentes. El objetivo es **ubicar dónde se pierde el tiempo** (etapas, grupos, reasignaciones) y por qué se incumple el SLA, y convertirlo en recomendaciones.

**Stack:** Docker · PostgreSQL 16 · SQL · Python (pandas, pm4py) · Power BI (PBIP)

> 🚧 En construcción: fases 1–8 terminadas.

## Preguntas de negocio

| # | Pregunta |
|---|---|
| P1 | ¿Cuánto tarda un incidente y en qué etapa se acumula la espera? |
| P2 | ¿Qué grupos de asignación son cuellos de botella? |
| P3 | ¿Cuánto cuestan las reasignaciones y reaperturas? |
| P4 | ¿Qué explica el incumplimiento de SLA? |
| P5 | ¿Cómo se comporta la demanda frente a la capacidad (backlog)? |

Detalle de KPIs e hipótesis: [`docs/01_negocio.md`](docs/01_negocio.md).

## Hallazgos principales

- **Reasignar cuesta caro:** la primera reasignación lleva la mediana de resolución de 0.7 h a 42 h. Los incidentes reasignados son el 46 % del volumen y el 73 % de las horas.
- **Un grupo concentra la demora:** Group 9 atiende el 2 % de los incidentes y se lleva el 16 % del tiempo de atención. El 20 % de los grupos concentra el 73 %.
- **Las esperas externas suman el 39 % del tiempo;** solo la espera de información del usuario pesa casi lo mismo que el trabajo activo.
- **Los lunes de 8 a 11 h son el pico** y dejan un backlog estable de unos 1,400 incidentes.

Detalle y prueba de hipótesis: [`docs/06_analisis.md`](docs/06_analisis.md).

## Recomendaciones

1. **Mejorar el enrutamiento de entrada:** reglas por categoría según el grupo que realmente resuelve. Evitar el 10 % de las reasignaciones sube el SLA global unos 1.5 puntos.
2. **Carril propio para Critical y High:** cola separada con escalamiento automático y corrección del reloj de SLA al cambiar de prioridad.
3. **Revisar Group 9:** reducir su tiempo a la mitad libera el 8 % del tiempo de atención de la mesa.
4. **Plazos para las esperas:** recordatorios a las 24 y 48 h y cierre a las 72 h sin respuesta del usuario.
5. **Turnos según la demanda:** refuerzo los lunes de 8 a 12 h y meta de tomar todo lo nuevo antes de 4 h.

Insights, hoja de ruta, metas a 90 días y limitaciones: [`docs/08_insights.md`](docs/08_insights.md).

## Dashboard

Power BI (PBIP) con 5 páginas, una por pregunta, generado por script desde los CSV de resultados. Detalle: [`docs/07_dashboard.md`](docs/07_dashboard.md).

![Resumen](dashboard/capturas/01_resumen.jpg)

## Perfilado inicial

- El 98 % de los incidentes se abrió entre marzo y mayo de 2016.
- Mediana de resolución: 0.92 días; p90: 15.9 días.
- Cumplimiento de SLA: 63.4 % global, pero **1.9 % en prioridad crítica y 0.5 % en alta**.
- El 45.6 % de los incidentes se reasigna al menos una vez.

Detalle y decisiones de calidad: [`docs/02_datos.md`](docs/02_datos.md).

## Cómo reproducir

1. Descargar el dataset de [UCI (id 498)](https://archive.ics.uci.edu/dataset/498) y descomprimir `incident_event_log.csv` en `data/raw/`.
2. `python -m venv .venv` y `.venv/Scripts/pip install -r requirements.txt`
3. `.venv/Scripts/python src/perfilado.py`
4. `Copy-Item .env.example .env` y `docker compose up -d --wait` (carga y limpieza en PostgreSQL, puerto 5433). Detalle y validación: [`docs/03_preparacion_datos.md`](docs/03_preparacion_datos.md).
5. Pruebas de calidad (32 chequeos): `Get-Content tests\pruebas_calidad.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda`. Detalle: [`docs/04_calidad.md`](docs/04_calidad.md).
6. Modelo dimensional (esquema `dw`): `Get-Content sql\dw\01_modelo.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda -q` y pruebas con `tests\pruebas_modelo.sql`. Detalle: [`docs/05_modelo.md`](docs/05_modelo.md).
7. Análisis (vistas `analisis` y CSV en `resultados/`): `.venv/Scripts/python -I src/exportar_analisis.py` y pruebas con `tests\pruebas_analisis.sql`. Detalle: [`docs/06_analisis.md`](docs/06_analisis.md).
8. Dashboard: `.venv/Scripts/python -I src/generar_pbip.py` y abrir `dashboard/mesa_ayuda.pbip` (pasos en [`docs/07_dashboard.md`](docs/07_dashboard.md)).

## Datos

*Incident Management Process Enriched Event Log*, UCI Machine Learning Repository, licencia CC BY 4.0. Los identificadores vienen anonimizados.
