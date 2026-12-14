# 02 · Datos y perfilado

Script: [`src/perfilado.py`](../src/perfilado.py) · Reporte completo: [`resultados/02_perfilado.md`](../resultados/02_perfilado.md)

## Estructura

- **141,712 eventos** de **24,918 incidentes**, 36 columnas, 0 filas duplicadas. Cada fila es una actualización del incidente en ServiceNow (`sys_mod_count` = número de actualización).
- Eventos por incidente: mediana 5, p90 10, máximo 58.
- Todos los incidentes terminan en `Closed`: no hay casos abiertos que recortar.
- Fechas en formato `d/m/aaaa HH:MM`, todas parseables; faltantes codificados como `?`.

## Diccionario resumido

| Grupo | Columnas | Uso en el análisis |
|---|---|---|
| Identidad y orden | `number`, `sys_mod_count`, `sys_updated_at`, `sys_updated_by` | Ordenar eventos y medir tiempo entre estados |
| Estado | `incident_state`, `active` | Etapas del proceso (New, Active, Awaiting *, Resolved, Closed) |
| Contadores | `reassignment_count`, `reopen_count` | Ping-pong entre grupos y reaperturas |
| SLA | `made_sla` | Cumplimiento (vale el del último evento) |
| Clasificación | `contact_type`, `location`, `category`, `subcategory`, `u_symptom`, `impact`, `urgency`, `priority` | Dimensiones de corte |
| Asignación | `assignment_group` (78), `assigned_to` (234) | Grupos y resolutores saturados |
| Ciclo de vida | `opened_at`, `resolved_at`, `closed_at` | MTTR y tiempos de ciclo |
| Casi vacías (>98 % nulos) | `cmdb_ci`, `problem_id`, `rfc`, `vendor`, `caused_by` | Se descartan |

## Hallazgos que cambian el plan

1. **El periodo real es marzo–mayo de 2016.** 98 % de los incidentes se abrió entre el 1 mar y el 31 may 2016 (8,995 / 7,934 / 7,508 por mes); de junio 2016 a feb 2017 hay solo 5–94 por mes. → El análisis temporal (P5) se limita a mar–may 2016 y los demás meses se tratan como cola.
2. **El cierre es automático ~5 días después de resolver** (mediana 5.0 días, p90 7.4) y `closed_at` coincide siempre con el último `sys_updated_at`. → El "cuello de botella" no se mide hasta `closed_at`: **el tiempo de servicio es `opened_at → resolved_at`**.
3. **El SLA casi nunca se cumple en prioridad alta:** cumplimiento final de 1.9 % en *Critical* y 0.5 % en *High*, frente a 64.5 % en *Moderate* y 84.1 % en *Low* (63.4 % global). Es el hallazgo más fuerte para P4.
4. **`made_sla` cambia de valor en 36.6 % de los incidentes** (pasa de true a false cuando vence). → Se usa el valor del último evento.
5. **Ping-pong frecuente:** 45.6 % de los incidentes tiene ≥1 reasignación y 38.4 % pasa por más de un grupo. Reaperturas: solo 1.1 %.
6. **Tiempo de resolución muy sesgado:** mediana 0.92 días, p90 15.9 días, máximo 336 días → reportar mediana y p90, no promedio.
7. **Canal casi único:** 99.1 % de los eventos son `Phone`; `contact_type` aporta poco como dimensión.

## Problemas de calidad (a tratar en la fase 3)

| Problema | Magnitud | Tratamiento propuesto |
|---|---|---|
| Estado `-100` | 5 eventos en 2 incidentes (INC0028089, INC0030413) | Eliminar esos eventos |
| `sys_mod_count` repetido / fechas fuera de orden | 5 eventos (los mismos `-100`) | Se resuelve con lo anterior |
| Primer evento no es `New` | 34 % de los incidentes (Active 6,504; Resolved 1,819) | Normal en el registro: el evento 0 refleja el estado al guardar. Tiempo de la primera etapa = `opened_at` → primer cambio |
| Cerrados sin `resolved_at` | 1,556 incidentes (6.2 %) | Excluir del MTTR; conservar en conteos y SLA |
| `sys_created_at` / `sys_created_by` nulos | 37.5 % de eventos | No se usan (`opened_at` está completo) |
| `assignment_group` nulo | 10.0 % de eventos | Etiquetar "Sin asignar": es la espera antes de asignar |
| `assigned_to` nulo | 19.4 % de eventos | Etiquetar "Sin resolutor" |
| `priority` / `category` cambian dentro del incidente | 1.5 % / 4.9 % | Dimensión = valor del último evento; registrar el cambio como atributo |
| `u_symptom` nulo | 23.3 % | "Sin síntoma" |
