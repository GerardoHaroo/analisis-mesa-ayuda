# Fase 6 · Análisis SQL

Cada pregunta de negocio ([`docs/01_negocio.md`](01_negocio.md)) se responde con una o más vistas del esquema `analisis`, construidas sobre el modelo `dw`. Cada vista está comentada en su archivo de [`sql/analisis/`](../sql/analisis/) y se exporta a `resultados/<vista>.csv`.

## Ejecutar

Con el contenedor arriba y el esquema `dw` construido:

```powershell
.venv\Scripts\python -I src\exportar_analisis.py
Get-Content tests\pruebas_analisis.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda
```

El script crea las vistas y escribe los CSV. Hay 23 pruebas que comprueban que cada vista cuadra con `dw`: incidentes, horas, tramos, Pareto, días y factores. **Resultado: 23 de 23 en OK.**

## Vistas

| Pregunta | Vista / CSV | Grano |
|---|---|---|
| P1 | `p1_resumen_tiempos` | prioridad, más una fila Total |
| P1 | `p1_tiempo_por_estado` | estado |
| P2 | `p2_grupos` | grupo de asignación, con ranking y Pareto |
| P3 | `p3_reasignaciones` | número de reasignaciones (0 a 5+) |
| P3 | `p3_reaperturas` | reabierto sí o no |
| P4 | `p4_sla_factores` | factor × valor (formato largo) |
| P4 | `p4_resumen_factores` | factor |
| P5 | `p5_demanda_dia_hora` | día de la semana × hora |
| P5 | `p5_backlog_diario` | día (mar–may 2016) |
| P5 | `p5_dia_semana` | día de la semana |

## Reglas comunes

- **MTTR**: `resolved_at − opened_at` de los 23,362 incidentes resueltos. Se reportan la mediana y el p90 porque la distribución tiene una cola muy larga (promedio de 178 h contra una mediana de 22 h).
- **Tiempo de atención**: tramos de tipo Entrada (New), Trabajo (Active) y Espera (Awaiting …). Resolved se excluye porque es la espera del cierre automático (unos 5 días) y no trabajo de la mesa.
- **Grupo**: en P2 el tiempo se atribuye al grupo que tenía el incidente en cada tramo. Las columnas `incidentes_finales`, `mttr_mediana_h` y `pct_sla` usan el grupo final.
- **Muestra suficiente**: en P4 solo se comparan los valores con al menos 100 incidentes.
- **Periodo**: P5 usa marzo a mayo de 2016. El backlog de las primeras semanas de marzo está subestimado porque el registro empieza el 29 de febrero y no incluye los incidentes abiertos antes de esa fecha.

## Resultados

### P1 · ¿Cuánto tarda un incidente y en qué etapa se acumula la espera?

| Prioridad | Incidentes | MTTR mediana (h) | MTTR p90 (h) | % SLA |
|---|---:|---:|---:|---:|
| 1 - Critical | 270 | 80.3 | 616 | 1.9 |
| 2 - High | 408 | 38.2 | 382 | 0.5 |
| 3 - Moderate | 23,466 | 21.6 | 375 | 64.5 |
| 4 - Low | 774 | 5.0 | 502 | 84.1 |
| **Total** | **24,918** | **22.1** | **382** | **63.4** |

- **La prioridad funciona al revés.** Los incidentes críticos tardan 16 veces más que los de prioridad baja (mediana) y casi ninguno cumple el SLA.
- **Dónde está el tiempo de atención:** Active 34.4 %, Awaiting User Info 30.0 %, New 26.4 % y las otras esperas 9.2 %.
- **Las esperas externas suman el 39.2 %.** Son pocos tramos, pero muy largos: la mediana de Awaiting User Info es de 55 h y la de Awaiting Vendor de 595 h. Un tramo típico de Active dura 2.8 h.
- **New se lleva el 26 % del tiempo.** Los incidentes esperan a que alguien los tome: la mediana es baja (1.6 h), pero el p90 llega a 75 h.

### P2 · ¿Qué grupos son cuellos de botella?

- **Concentración:** el 20 % de los grupos (16 de 79) concentra el 72.9 % del tiempo de atención y el 72.6 % del tiempo de espera.
- **Group 9 es el mayor cuello de botella.** Atiende apenas 454 incidentes, pero se lleva el 16.4 % de todo el tiempo. Sus incidentes acumulan una mediana de 1,272 h en el grupo y solo el 2.1 % de los que cierra cumple el SLA.
- **«Sin asignar» es el segundo en tiempo (7.5 %).** 3,590 incidentes pasan por él y 2,157 terminan sin grupo.
- **Group 70 es la primera línea eficiente.** Atiende 13,419 incidentes con una mediana de 0.5 h por incidente y cierra 9,444 con un 83.8 % de SLA.
- **Esperas fuera del grupo:** en Group 66 el 82 % de su tiempo es espera, y en Group 31 el 57 %. Su demora depende sobre todo de terceros o de los usuarios.

### P3 · ¿Cuánto cuestan las reasignaciones y las reaperturas?

| Reasignaciones | % incidentes | MTTR mediana (h) | Horas extra vs. 0 | % SLA |
|---|---:|---:|---:|---:|
| 0 | 54.4 | 0.7 | 0 | 78.4 |
| 1 | 25.0 | 42.1 | +41 | 57.1 |
| 2 | 9.2 | 103.0 | +102 | 39.9 |
| 3 | 5.0 | 146.1 | +145 | 32.9 |
| 4 | 2.8 | 186.1 | +185 | 25.2 |
| 5+ | 3.7 | 292.1 | +291 | 14.3 |

- **La primera reasignación es la más cara.** Lleva la mediana de 0.7 h a 42 h, y cada salto adicional suma de 40 a 60 h más.
- **Peso en el total:** los incidentes reasignados son el 45.6 % del volumen, pero acumulan el 72.6 % de las horas de resolución.
- **Reaperturas:** son pocas (275, el 1.1 %), pero multiplican la mediana por 11 (237 h contra 21 h), tienen casi 3 veces más eventos y su SLA baja al 24.4 %.

### P4 · ¿Qué explica el incumplimiento de SLA?

Brecha entre el mejor y el peor valor de cada factor (valores con al menos 100 incidentes):

| Factor | Mín. % SLA | Máx. % SLA | Brecha (pts) |
|---|---:|---:|---:|
| Prioridad | 0.5 | 84.1 | 83.6 |
| Grupo final | 13.0 | 89.1 | 76.1 |
| Categoría | 20.8 | 91.1 | 70.3 |
| Cambio de prioridad | 14.6 | 64.2 | 49.6 |
| Usa base de conocimiento | 26.8 | 69.5 | 42.7 |
| Reasignado | 45.6 | 78.4 | 32.8 |
| Varios grupos | 46.2 | 74.2 | 28.0 |
| Canal | 56.3 | 63.5 | 7.2 |

- **La prioridad separa más, pero afecta a pocos.** Critical y High suman 678 incidentes. En volumen, lo que más pesa es el grupo y la reasignación: el 45.6 % de los incidentes se reasigna y su SLA cae del 78 % al 46 %.
- **Cambiar la prioridad a mitad de camino hunde el SLA a 14.6 %.** Lo más probable es que el reloj del SLA se ajuste a la nueva prioridad, más exigente.
- **Los incidentes que consultan la base de conocimiento cumplen menos** (27 % contra 70 %). Lo más probable es que marque casos difíciles, no que la consulta cause el retraso.
- **El canal no importa:** el 99 % entra por teléfono.

### P5 · ¿Cómo se comporta la demanda frente a la capacidad?

| Día | Abiertos/día | Resueltos/día | Neto |
|---|---:|---:|---:|
| Lun | 437.6 | 393.2 | +44.5 |
| Mar | 349.4 | 344.0 | +5.4 |
| Mié | 371.2 | 348.2 | +23.0 |
| Jue | 311.5 | 319.5 | −8.1 |
| Vie | 291.7 | 268.3 | +23.4 |
| Sáb | 48.9 | 53.8 | −4.8 |
| Dom | 42.7 | 41.7 | +1.0 |

- **Picos predecibles:** el lunes recibe un 40 % más que el jueves, y entre las 8 y las 11 h del lunes está la hora más cargada de la semana (60 incidentes por hora en promedio, a las 9 h).
- **El lunes acumula:** es el día con mayor neto positivo (+44.5), y la capacidad del resto de la semana apenas lo absorbe.
- **Backlog:** entre abril y mayo se mantiene entre 1,220 y 1,872 incidentes abiertos (1,389 en promedio). No crece sin control, pero tampoco baja: la mesa trabaja siempre con casi 4 días hábiles de demanda pendientes (1,389 ÷ 352 abiertos por día hábil).

## Hipótesis

| # | Hipótesis | Resultado | Evidencia |
|---|---|---|---|
| 1 | Cada reasignación añade más tiempo que cualquier etapa de atención | **Se confirma** | +41 h por la primera reasignación, contra una mediana de 2.8 h por tramo Active y de 55 h por tramo Awaiting User Info |
| 2 | Pocos grupos (≈20 %) concentran la mayor parte del tiempo de espera | **Se confirma** | El 20 % de los grupos concentra el 72.6 % de la espera. Solo Group 9 tiene el 16 % del tiempo |
| 3 | Las esperas (*Awaiting*) son el mayor contribuyente a los tiempos largos | **Parcial** | En conjunto son el 39 % del tiempo y los tramos más largos, pero Active (34 %) es el estado individual con más horas |
| 4 | El SLA depende más del grupo y las reasignaciones que de la prioridad | **Se rechaza en brecha, se confirma en volumen** | La prioridad separa 84 puntos y el grupo 76, pero solo 678 incidentes son Critical o High. Las reasignaciones afectan al 46 % del volumen |
| 5 | Hay picos de demanda predecibles los mismos días | **Se confirma** | Lunes de 8 a 11 h. El lunes deja +44 incidentes netos por semana |
