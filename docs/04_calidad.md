# Fase 4 · Calidad de datos

Esta fase comprueba que el esquema `clean` cumple las reglas que suponen las fases siguientes: el modelo dimensional, los tiempos por estado y los KPIs. Las pruebas están en [`tests/pruebas_calidad.sql`](../tests/pruebas_calidad.sql). Cada fila compara un valor esperado con el real y da OK o FALLA.

```powershell
Get-Content tests\pruebas_calidad.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda
```

**Resultado: 32 de 32 pruebas en OK.**

## Grupos de pruebas

| Grupo | Pruebas | Qué cubre |
|---|---:|---|
| integridad | 6 | Llave única por incidente y por (incidente, seq), formato `INC0000000`, eventos sin incidente, `seq` continuo de 1 a n y `n_eventos` igual al conteo real |
| dominio | 8 | Valores válidos de estado (8), prioridad (4), impacto y urgencia (3), canal (5) y `closed_code` (code 1–17); booleanos y contadores sin nulos ni negativos; ningún nulo en las columnas con etiqueta «Sin …» |
| consistencia | 7 | Prioridad derivada de la matriz impacto × urgencia, duraciones no negativas, cierre después de la resolución, `closed_at` igual al último evento, contadores que nunca bajan, ningún incidente activo al final y `horas_resolucion` igual a la diferencia de fechas |
| conocido | 11 | Casos del origen que se conservan a propósito (tabla siguiente) |

### Matriz de prioridad verificada

Los 141,707 eventos cumplen esta regla, así que la prioridad no aporta información adicional al impacto y la urgencia:

| Impacto \ Urgencia | 1 - High | 2 - Medium | 3 - Low |
|---|---|---|---|
| **1 - High** | 1 - Critical | 2 - High | 3 - Moderate* |
| **2 - Medium** | 2 - High | 3 - Moderate | 4 - Low |
| **3 - Low** | 3 - Moderate | 4 - Low | 4 - Low |

\* La combinación High × Low no aparece en los datos. Se asume el valor estándar de ITIL.

## Casos conocidos que se conservan

| Caso | Incidentes | Tratamiento |
|---|---:|---|
| Primer evento anterior a `opened_at` | 5 | Son INC0000130, 0131, 0134, 0135 y 0164, del 29 feb 2016, el primer día del registro. Coinciden con los `sys_mod_count` desfasados de la fase 3. Se conservan; el orden de `seq` ya usa la fecha |
| Sin `resolved_at` | 1,556 | Se cerraron sin pasar por Resolved. Quedan fuera del MTTR y se cuentan aparte |
| Sin `closed_code` | 107 | Se agrupan como «Sin código» en el análisis |
| Sin `resolved_by` | 99 | No se usan en el análisis por resolutor |
| Sin `opened_by` | 714 | No afecta las preguntas P1–P5 |
| Sin `caller_id` | 3 | No afecta las preguntas P1–P5 |
| Grupo final «Sin asignar» | 2,157 | El análisis de grupos (P2) los muestra como una categoría propia, porque representan trabajo sin dueño |
| Resolutor final «Sin resolutor» | 725 | Igual que el anterior, en el nivel de persona |
| «Sin síntoma» | 5,839 | Categoría propia en el análisis de factores (P4) |
| Abiertos fuera de mar–may 2016 | 481 | Se filtran con `periodo_principal` en las series de tiempo (P5). Las demás preguntas los incluyen |
| Resolución mayor a 90 días | 335 | Son reales y forman la cola larga. Por eso los KPIs de tiempo usan mediana y p90 en lugar de promedio |

## Qué queda listo para la fase 5

- `seq` es continuo y cronológico, así que `LEAD(updated_at) OVER (PARTITION BY incidente ORDER BY seq)` da directamente la duración de cada estado.
- Los contadores de reasignación y reapertura son monótonos: su valor final en `clean.incidentes` es el total del incidente.
- La prioridad se puede modelar como dimensión derivada del impacto y la urgencia, sin contradicciones.
