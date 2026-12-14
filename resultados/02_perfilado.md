# Perfilado · incident_event_log.csv

- Eventos (filas): **141,712** · Incidentes: **24,918** · Columnas: **36**
- Filas duplicadas exactas: **0**
- Eventos por incidente: mediana 5, p90 10, máx 58

## Columnas

| Columna | Nulos (`?`) | % nulos | Distintos | Valor más frecuente |
|---|---:|---:|---:|---|
| number | 0 | 0.0 % | 24,918 | INC0019396 |
| incident_state | 0 | 0.0 % | 9 | Active |
| active | 0 | 0.0 % | 2 | true |
| reassignment_count | 0 | 0.0 % | 28 | 0 |
| reopen_count | 0 | 0.0 % | 9 | 0 |
| sys_mod_count | 0 | 0.0 % | 115 | 0 |
| made_sla | 0 | 0.0 % | 2 | true |
| caller_id | 29 | 0.0 % | 5,244 | Caller 1904 |
| opened_by | 4,835 | 3.4 % | 207 | Opened by  17 |
| opened_at | 0 | 0.0 % | 19,849 | 14/4/2016 20:42 |
| sys_created_by | 53,076 | 37.5 % | 185 | Created by 10 |
| sys_created_at | 53,076 | 37.5 % | 11,552 | 4/7/2016 14:50 |
| sys_updated_by | 0 | 0.0 % | 846 | Updated by 908 |
| sys_updated_at | 0 | 0.0 % | 50,664 | 24/3/2016 18:40 |
| contact_type | 0 | 0.0 % | 5 | Phone |
| location | 76 | 0.1 % | 224 | Location 204 |
| category | 78 | 0.1 % | 58 | Category 26 |
| subcategory | 111 | 0.1 % | 254 | Subcategory 174 |
| u_symptom | 32,964 | 23.3 % | 525 | Symptom 491 |
| cmdb_ci | 141,267 | 99.7 % | 50 | cmdb_ci 31 |
| impact | 0 | 0.0 % | 3 | 2 - Medium |
| urgency | 0 | 0.0 % | 3 | 2 - Medium |
| priority | 0 | 0.0 % | 4 | 3 - Moderate |
| assignment_group | 14,213 | 10.0 % | 78 | Group 70 |
| assigned_to | 27,496 | 19.4 % | 234 | Resolver 17 |
| knowledge | 0 | 0.0 % | 2 | false |
| u_priority_confirmation | 0 | 0.0 % | 2 | false |
| notify | 0 | 0.0 % | 2 | Do Not Notify |
| problem_id | 139,417 | 98.4 % | 252 | Problem ID  14 |
| rfc | 140,721 | 99.3 % | 181 | CHG0000132 |
| vendor | 141,468 | 99.8 % | 4 | code 8s |
| caused_by | 141,689 | 100.0 % | 3 | CHG0000097 |
| closed_code | 714 | 0.5 % | 17 | code 6 |
| resolved_by | 226 | 0.2 % | 216 | Resolved by 15 |
| resolved_at | 3,141 | 2.2 % | 18,505 | 3/6/2016 16:29 |
| closed_at | 0 | 0.0 % | 2,707 | 24/3/2016 18:59 |

## Fechas (formato d/m/aaaa HH:MM)

| Columna | No parseables (no nulas) | Mín | Máx |
|---|---:|---|---|
| opened_at | 0 | 2016-02-29 01:16:00 | 2017-02-16 14:17:00 |
| sys_created_at | 0 | 2016-02-29 01:23:00 | 2017-01-27 16:59:00 |
| sys_updated_at | 0 | 2016-02-29 01:23:00 | 2017-02-18 15:00:00 |
| resolved_at | 0 | 2016-02-29 09:04:00 | 2017-02-17 00:47:00 |
| closed_at | 0 | 2016-02-29 17:47:00 | 2017-02-18 15:00:00 |

## Distribuciones categóricas (sobre eventos)

**incident_state**: Active=38,716 · New=36,407 · Resolved=25,751 · Closed=24,985 · Awaiting User Info=14,642 · Awaiting Vendor=707 · Awaiting Problem=461 · Awaiting Evidence=38 · -100=5

**active**: true=116,726 · false=24,986

**made_sla**: true=132,497 · false=9,215

**contact_type**: Phone=140,462 · Self service=995 · Email=220 · IVR=18 · Direct opening=17

**impact**: 2 - Medium=134,335 · 3 - Low=3,886 · 1 - High=3,491

**urgency**: 2 - Medium=134,094 · 1 - High=4,020 · 3 - Low=3,598

**priority**: 3 - Moderate=132,452 · 4 - Low=4,030 · 2 - High=2,972 · 1 - Critical=2,258

**knowledge**: false=116,349 · true=25,363

**u_priority_confirmation**: false=100,740 · true=40,972

**notify**: Do Not Notify=141,593 · Send Email=119

**closed_code**: code 6=86,583 · code 7=20,733 · code 9=13,562 · code 8=5,646 · code 5=4,469 · code 1=3,265 · code 10=1,678 · code 11=1,493 · code 4=1,139 · code 16=1,091 · nan=714 · code 3=608 · code 2=349 · code 15=183 · code 17=115 · code 13=59 · code 12=13 · code 14=12

- **assignment_group**: 78 valores distintos
- **category**: 58 valores distintos
- **location**: 224 valores distintos
- **assigned_to**: 234 valores distintos

## Consistencia por incidente

Estado final por incidente: Closed=24,918

- `opened_at` cambia dentro del incidente en **0** incidentes (0.0 %)
- `priority` cambia dentro del incidente en **383** incidentes (1.5 %)
- `category` cambia dentro del incidente en **1,216** incidentes (4.9 %)
- `caller_id` cambia dentro del incidente en **3** incidentes (0.0 %)
- `made_sla` cambia dentro del incidente en **9,114** incidentes (36.6 %)
- Incidentes que pasan por más de un grupo: **9,575** (38.4 %)
- Eventos con `sys_updated_at` anterior al evento previo (orden por sys_mod_count): **5**
- Eventos con `sys_mod_count` repetido dentro del incidente: **5**
- Incidentes con `resolved_at` < `opened_at`: **0**
- Incidentes con `closed_at` < `resolved_at`: **0**
- Incidentes con `sys_created_at` nulo: **11,495**
- Incidentes cerrados sin `resolved_at`: **1,556**

Días hasta resolución (último evento): mediana 0.92, p90 15.90, máx 336.3

Incidentes que cumplen SLA (último evento): 63.4 %
Con ≥1 reasignación: 45.6 % · con ≥1 reapertura: 1.1 %
