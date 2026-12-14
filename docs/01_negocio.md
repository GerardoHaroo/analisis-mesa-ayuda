# 01 · Entendimiento del negocio

## Problema

La mesa de ayuda de TI recibe incidentes que pasan por varias etapas (registro → asignación → atención → resolución → cierre). Cuando una etapa se satura o un incidente rebota entre grupos, sube el tiempo de resolución y se incumple el SLA. El objetivo es **ubicar dónde se pierde el tiempo** y proponer acciones concretas.

## Fuente

*Incident Management Process Enriched Event Log* (UCI Machine Learning Repository, id 498, licencia CC BY 4.0). Registro de eventos exportado de ServiceNow de una empresa de TI: cada fila es una actualización de un incidente. Cifras de la ficha (se verifican en la fase 2): ~141,700 eventos, ~24,900 incidentes, 36 columnas; los faltantes vienen como `?`.

## Preguntas de negocio

| # | Pregunta | Área que la usa |
|---|---|---|
| P1 | ¿Cuánto tarda un incidente de punta a punta y en qué etapa se acumula la espera? | Gerencia de Soporte |
| P2 | ¿Qué grupos de asignación concentran carga y tiempos altos (cuellos de botella)? | Coordinación de Mesa |
| P3 | ¿Cuánto cuestan las reasignaciones ("ping-pong") y las reaperturas? | Mejora Continua |
| P4 | ¿Qué factores explican el incumplimiento de SLA (prioridad, categoría, canal, grupo)? | Calidad de Servicio |
| P5 | ¿Cómo varía la demanda por día y hora frente a la capacidad de atención (backlog)? | Planeación de Turnos |

## KPIs

| KPI | Definición |
|---|---|
| Tiempo de resolución (MTTR) | `resolved_at − opened_at`, mediana y percentil 90 |
| Tiempo por etapa | Tiempo entre cambios consecutivos de `incident_state` |
| % cumplimiento SLA | Incidentes con `made_sla = true` / total |
| Tasa de reasignación | % de incidentes con `reassignment_count ≥ 1`; promedio de saltos |
| Tasa de reapertura | % de incidentes con `reopen_count ≥ 1` |
| Resolución al primer contacto | % resueltos sin reasignación |
| Backlog | Incidentes abiertos al cierre de cada día |

## Hipótesis iniciales

1. Cada reasignación añade más tiempo que cualquier etapa de atención.
2. Pocos grupos (≈20 %) concentran la mayor parte del tiempo de espera.
3. El estado "En espera" (*Awaiting user / vendor*) es el mayor contribuyente a tiempos largos.
4. El incumplimiento de SLA depende más del grupo y las reasignaciones que de la prioridad.
5. Hay picos de demanda predecibles que generan backlog los mismos días de la semana.

## Fases del proyecto

1. Negocio (este documento) · 2. Datos y perfilado · 3. Preparación · 4. Calidad · 5. Modelo dimensional · 6. Análisis SQL (P1–P5) · 7. Dashboard Power BI · 8. Insights y recomendaciones · 9. README y publicación.
