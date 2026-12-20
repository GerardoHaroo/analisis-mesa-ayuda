# Fase 8 · Insights y recomendaciones

Esta fase traduce los resultados de la fase 6 ([`docs/06_analisis.md`](06_analisis.md)) en decisiones para la mesa de ayuda. Cada recomendación dice qué problema ataca, qué hacer, a quién le toca y cómo medir si funcionó. Las cifras salen de los CSV de `resultados/`; los escenarios de impacto son estimaciones simples, no un pronóstico.

## Resumen ejecutivo

La mesa no tiene un problema de volumen: el backlog se mantiene estable (unos 1,400 incidentes) y el 54 % de los casos se resuelve sin reasignar en menos de una hora (mediana). **El tiempo se pierde en tres lugares:**

1. **Reasignaciones.** El 46 % de los incidentes cambia de grupo y acumula el 73 % de las horas de resolución. La primera reasignación sube la mediana de 0.7 h a 42 h.
2. **Pocos grupos y largas esperas.** El 20 % de los grupos concentra el 73 % del tiempo de atención, y Group 9 solo se lleva el 16 %. Las esperas externas (usuario, proveedor, problema) suman el 39 % del tiempo.
3. **Prioridades sin carril propio.** Critical y High cumplen el SLA en menos del 2 % de los casos y tardan más que los de prioridad baja.

La mejor palanca por volumen es **reducir reasignaciones**; la más urgente por riesgo es **dar a Critical y High un flujo propio**.

## Insights

| # | Insight | Evidencia | Pregunta |
|---|---|---|---|
| I1 | El enrutamiento inicial es el mayor generador de demora | 1ª reasignación: 0.7 → 42 h de mediana; SLA 78 % sin reasignar contra 46 % con reasignación | P3, P4 |
| I2 | La demora está concentrada, no repartida | 16 de 79 grupos = 73 % del tiempo; Group 9 = 16.4 % con 454 incidentes y 2.1 % de SLA | P2 |
| I3 | Casi 4 de cada 10 horas se esperan a alguien fuera del grupo | Awaiting User Info 30 % (mediana 55 h); Awaiting Vendor 6.6 % (mediana 595 h) | P1 |
| I4 | Los incidentes tardan en ser tomados | New = 26 % del tiempo; p90 de 75 h en ese estado; «Sin asignar» es el 2.º «grupo» en horas (7.5 %) | P1, P2 |
| I5 | La prioridad no cambia el trato | Critical: mediana 80 h y SLA 1.9 %; Low: 5 h y 84 %. Cambiar prioridad a mitad de camino: SLA 14.6 % | P1, P4 |
| I6 | La primera línea funciona | Group 70: 13,419 incidentes, 0.5 h por incidente, SLA 83.8 % | P2 |
| I7 | La demanda es predecible | Lunes +40 % sobre el jueves; el 48 % del volumen del lunes entra de 8 a 11 h; neto +44.5 incidentes cada lunes | P5 |
| I8 | Algunas categorías concentran casos difíciles | Category 45 (602 inc., SLA 26 %), 34 (501, SLA 34 %, mediana 405 h), 40 (436, 39 %), 46 (2,432, 48 %) | P4 |

## Recomendaciones

Ordenadas por impacto esperado y esfuerzo.

### R1 · Mejorar el enrutamiento de entrada (ataca I1, I4, I6)

- **Qué hacer:** reglas de asignación por categoría y subcategoría basadas en el grupo que finalmente resuelve cada tipo de caso (el histórico ya lo dice); revisar los 20 pares «grupo de origen → grupo destino» más frecuentes; que la primera línea (Group 70) pueda resolver o escalar con un guion por categoría.
- **Responsable:** Coordinación de Mesa con Mejora Continua.
- **Impacto estimado:** si el 10 % de los incidentes reasignados se resolviera en el primer grupo, unas 1,100 incidencias pasarían del 46 % al 78 % de SLA: **+1.5 puntos de SLA global**. Con el 20 %, **+3 puntos** y unas 52,000 horas menos de resolución (solo contando el salto de la primera reasignación).
- **Cómo medir:** tasa de reasignación (hoy 45.6 %) y resolución sin reasignar (hoy 51.4 %).

### R2 · Carril propio para Critical y High (ataca I5)

- **Qué hacer:** cola separada con atención en menos de 1 hora, escalamiento automático si no hay avance, y revisión semanal de los casos que incumplen. Corregir la regla del reloj de SLA al cambiar de prioridad (383 incidentes, 14.6 % de SLA): o se recalcula desde el cambio o se marca aparte.
- **Responsable:** Gerencia de Soporte y Calidad de Servicio.
- **Impacto estimado:** son solo 678 incidentes (2.7 %), así que mueven poco el SLA global, pero son los de mayor impacto para el negocio. Llevarlos al nivel de Moderate (64 %) es la meta mínima.
- **Cómo medir:** % SLA y mediana de MTTR de Critical y High por separado.

### R3 · Revisión a fondo de Group 9 y de los grupos con más espera (ataca I2, I3)

- **Qué hacer:** analizar los 454 incidentes de Group 9 (qué categorías recibe, de qué grupos le llegan, cuánto tiempo pasan sin movimiento) y decidir si le falta capacidad, si recibe casos que no le tocan o si depende de un tercero. En Group 66, 65, 33 y 24, donde más del 75 % del tiempo es espera, revisar contratos o acuerdos con proveedores y usuarios.
- **Responsable:** Coordinación de Mesa.
- **Impacto estimado:** reducir a la mitad el tiempo de Group 9 libera el **8 % del tiempo total de atención** de la mesa.
- **Cómo medir:** horas por incidente y % del tiempo total de Group 9; % de espera por grupo.

### R4 · Política de esperas con plazo (ataca I3)

- **Qué hacer:** en *Awaiting User Info*, recordatorio automático a las 24 h y a las 48 h, y cierre o devolución a las 72 h si el usuario no responde (con opción de reabrir). En *Awaiting Vendor*, plazos de respuesta en los contratos y escalamiento al superar la mediana actual.
- **Responsable:** Calidad de Servicio.
- **Impacto estimado:** Awaiting User Info suma 1.23 millones de horas en 7,234 tramos y su p90 es de 334 h; poner un tope de 72 h recorta sobre todo esa cola larga. Hay que medirlo antes de fijar la regla, porque parte de esas esperas puede ser legítima.
- **Cómo medir:** % del tiempo en estados *Awaiting* (hoy 39 %) y mediana por tramo.

### R5 · Turnos según la demanda (ataca I7)

- **Qué hacer:** reforzar el lunes de 8 a 12 h (entrada escalonada desde las 7 h o personal movido del viernes por la tarde, cuando la demanda baja) y una meta explícita de tomar todo lo nuevo antes de 4 h (hoy el p90 en New es de 75 h).
- **Responsable:** Planeación de Turnos.
- **Impacto estimado:** absorber el neto del lunes (+44.5) evita que la semana arranque con backlog extra; bajar el backlog promedio de 1,389 a unos 1,000 equivale a pasar de casi 4 a menos de 3 días hábiles de demanda pendiente.
- **Cómo medir:** backlog al cierre del lunes y tiempo en New.

### R6 · Base de conocimiento para las categorías difíciles (ataca I8)

- **Qué hacer:** artículos y guiones de diagnóstico para Category 45, 34, 40, 61 y 46, empezando por los pasos que hoy provocan reasignación. Que la consulta a la base de conocimiento se use como señal temprana de caso complejo (hoy esos casos cumplen 27 % de SLA contra 70 %) para escalarlos antes.
- **Responsable:** Mejora Continua.
- **Cómo medir:** SLA y reasignación por categoría.

## Hoja de ruta

| Plazo | Acciones |
|---|---|
| 0–30 días | R2 (carril Critical/High y regla del reloj de SLA) · R5 (turno del lunes) · tablero de seguimiento semanal |
| 30–90 días | R1 (reglas de enrutamiento) · R3 (revisión de Group 9) · R4 (recordatorios y plazos de espera) |
| 90+ días | R6 (base de conocimiento) · revisión de contratos con proveedores |

## Tablero de seguimiento

El dashboard de la fase 7 ya cubre los indicadores base. Las metas propuestas:

| KPI | Hoy | Meta a 90 días |
|---|---:|---:|
| Tasa de reasignación | 45.6 % | ≤ 38 % |
| % SLA global | 63.4 % | ≥ 67 % |
| % SLA Critical + High | < 2 % | ≥ 50 % |
| % del tiempo en esperas | 39 % | ≤ 32 % |
| Tiempo en New (p90) | 75 h | ≤ 8 h |
| Backlog promedio | 1,389 | ≤ 1,100 |

## Limitaciones

- **Tres meses de datos** (mar–may 2016): no se ve estacionalidad anual.
- **Datos anonimizados:** no se sabe qué hace cada grupo ni cada categoría, así que las recomendaciones por grupo son hipótesis que hay que validar con la operación.
- **Correlación, no causa:** la relación entre reasignación y demora puede reflejar casos más complejos desde el inicio. Los escenarios de impacto suponen que el incidente que deja de reasignarse se comporta como los no reasignados, lo cual es optimista.
- **Sin datos de capacidad** (personas por turno): el análisis de demanda contra capacidad usa resoluciones como aproximación.
- **SLA tal como lo registra el sistema:** no se conoce la regla exacta del reloj ni sus pausas.
