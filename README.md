# Cuellos de botella en una mesa de ayuda de TI

Análisis de punta a punta del registro de eventos de una mesa de ayuda (ServiceNow): 141,707 eventos de 24,918 incidentes (mar–may 2016). El objetivo es **ubicar dónde se pierde el tiempo** (etapas, grupos, reasignaciones), explicar por qué se incumple el SLA y convertirlo en recomendaciones para la operación.

**Stack:** Docker · PostgreSQL 16 · SQL (CTE, funciones de ventana, islas y huecos, modelo dimensional) · Python (pandas) · Power BI (PBIP)

![Resumen del dashboard](dashboard/capturas/01_resumen.jpg)

## Resultados clave

| Indicador | Valor |
|---|---|
| Tiempo de resolución (MTTR) | Mediana 22 h · p90 382 h |
| Cumplimiento de SLA | 63.4 % global · 1.9 % Critical · 0.5 % High |
| Reasignaciones | 46 % de los incidentes y 73 % de las horas de resolución |
| Concentración | 20 % de los grupos = 73 % del tiempo de atención |
| Esperas externas | 39 % del tiempo de atención |
| Backlog | ~1,400 incidentes abiertos (casi 4 días hábiles de demanda) |

1. **Reasignar es lo más caro:** la primera reasignación lleva la mediana de 0.7 h a 42 h, y el SLA cae del 78 % al 46 %.
2. **La demora está concentrada:** Group 9 atiende el 2 % de los incidentes y se lleva el 16 % de todo el tiempo de atención, con un 2.1 % de SLA.
3. **Casi 4 de cada 10 horas se espera a alguien de fuera:** la espera de información del usuario (30 %) pesa casi lo mismo que el trabajo activo (34 %).
4. **La prioridad funciona al revés:** un incidente Critical tarda 16 veces más que uno Low (mediana) y casi nunca cumple el SLA.
5. **La demanda es predecible:** los lunes de 8 a 11 h son el pico de la semana y cada lunes deja 44 incidentes netos de más.

Detalle y prueba de hipótesis: [`docs/06_analisis.md`](docs/06_analisis.md). Insights, impacto estimado y metas: [`docs/08_insights.md`](docs/08_insights.md).

## Preguntas de negocio

| # | Pregunta | Área |
|---|---|---|
| P1 | ¿Cuánto tarda un incidente y en qué etapa se acumula la espera? | Gerencia de Soporte |
| P2 | ¿Qué grupos de asignación son cuellos de botella? | Coordinación de Mesa |
| P3 | ¿Cuánto cuestan las reasignaciones y las reaperturas? | Mejora Continua |
| P4 | ¿Qué explica el incumplimiento de SLA? | Calidad de Servicio |
| P5 | ¿Cómo se comporta la demanda frente a la capacidad (backlog)? | Planeación de Turnos |

KPIs, definiciones e hipótesis: [`docs/01_negocio.md`](docs/01_negocio.md).

## Recomendaciones principales

| Prioridad | Recomendación | Impacto estimado | Área |
|---|---|---|---|
| 1 | Reglas de enrutamiento por categoría según el grupo que realmente resuelve | +1.5 a +3 pts de SLA global si se evita el 10–20 % de las reasignaciones | Coordinación de Mesa |
| 2 | Carril propio para Critical y High, y corrección del reloj de SLA al cambiar de prioridad | 678 incidentes de mayor impacto, hoy con SLA < 2 % | Gerencia de Soporte |
| 3 | Revisión a fondo de Group 9 y de los grupos con más del 75 % de espera | Reducir a la mitad el tiempo de Group 9 libera el 8 % del tiempo de atención | Coordinación de Mesa |
| 4 | Plazos para las esperas: recordatorios a las 24 y 48 h y cierre a las 72 h | Recorta la cola larga de Awaiting User Info (p90 334 h) | Calidad de Servicio |
| 5 | Refuerzo los lunes de 8 a 12 h y meta de tomar lo nuevo antes de 4 h | Backlog de ~1,400 a ~1,100 | Planeación de Turnos |

Hoja de ruta, metas a 90 días y limitaciones: [`docs/08_insights.md`](docs/08_insights.md).

## Proceso

```mermaid
flowchart LR
    A[CSV de UCI<br>141 mil eventos] --> B[raw<br>texto tal cual]
    B --> C[clean<br>eventos e incidentes]
    C --> D[dw<br>3 hechos, 10 dimensiones]
    D --> E[analisis<br>10 vistas P1-P5]
    E --> F[resultados/*.csv]
    F --> G[Power BI<br>5 páginas]
```

| Fase | Qué se hizo | Documento |
|---|---|---|
| Negocio | 5 preguntas, KPIs e hipótesis | [`01_negocio.md`](docs/01_negocio.md) |
| Datos | Fuente, diccionario y perfilado con pandas | [`02_datos.md`](docs/02_datos.md) |
| Preparación | Carga reproducible en PostgreSQL con Docker (`COPY`), 11 pruebas de conteo | [`03_preparacion_datos.md`](docs/03_preparacion_datos.md) |
| Calidad | 32 pruebas de integridad, dominio y consistencia | [`04_calidad.md`](docs/04_calidad.md) |
| Modelo | Hechos de incidente, tramo por estado y backlog diario; 28 pruebas | [`05_modelo.md`](docs/05_modelo.md) |
| Análisis | 10 vistas SQL comentadas, 23 pruebas de cuadre | [`06_analisis.md`](docs/06_analisis.md) |
| Dashboard | Power BI de 5 páginas generado por script, cifras cuadradas con SQL | [`07_dashboard.md`](docs/07_dashboard.md) |
| Insights | 8 insights, 6 recomendaciones con impacto, hoja de ruta y limitaciones | [`08_insights.md`](docs/08_insights.md) |

## Dashboard

Cinco páginas, una por pregunta: resumen de tiempos, grupos, reasignaciones, SLA y demanda con backlog.

| | |
|---|---|
| ![Grupos](dashboard/capturas/02_grupos.jpg) | ![Reasignaciones](dashboard/capturas/03_reasignaciones.jpg) |
| ![SLA](dashboard/capturas/04_sla.jpg) | ![Demanda y backlog](dashboard/capturas/05_demanda_backlog.jpg) |

## Reproducir

Requisitos: Docker Desktop, Python 3 y `incident_event_log.csv` descomprimido en `data/raw/` ([UCI, id 498](https://archive.ics.uci.edu/dataset/498)).

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env
docker compose up -d --wait
Get-Content sql\dw\01_modelo.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda -q
.venv\Scripts\python -I src\exportar_analisis.py
.venv\Scripts\python -I src\generar_pbip.py
```

Docker carga `raw` y construye `clean` al iniciar (puerto 5433). Después se crea el modelo `dw`, el script de análisis genera las vistas y los CSV de `resultados/`, y el último arma el proyecto de Power BI. Las pruebas están en `tests/` y se corren igual que el modelo, por ejemplo:

```powershell
Get-Content tests\pruebas_calidad.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda
```

El perfilado inicial se genera con `src\perfilado.py`. Para abrir el dashboard, ver [`docs/07_dashboard.md`](docs/07_dashboard.md).

## Estructura

```
docs/          documentación por fase
sql/staging/   esquema raw, carga y limpieza
sql/dw/        modelo dimensional
sql/analisis/  vistas de análisis (P1-P5)
src/           perfilado, exportación a CSV y generador del PBIP
tests/         pruebas de conteo, calidad, modelo y análisis
resultados/    CSV exportados y perfilado
dashboard/     proyecto de Power BI y capturas
```

## Limitaciones

- Solo tres meses de datos (mar–may 2016): no se ve estacionalidad anual.
- Grupos, categorías y usuarios vienen anonimizados, así que las recomendaciones por grupo deben validarse con la operación.
- La relación entre reasignación y demora es una correlación: los casos reasignados pueden ser más complejos desde el inicio.
- No hay datos de personal por turno; la capacidad se aproxima con las resoluciones.
- El SLA se toma tal como lo registra el sistema, sin conocer la regla exacta del reloj.

## Datos y licencia

*Incident Management Process Enriched Event Log*, UCI Machine Learning Repository, licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). El CSV de origen no se incluye en el repositorio; `resultados/` solo tiene agregados.
