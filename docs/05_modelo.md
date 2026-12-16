# Fase 5 · Modelo dimensional

El esquema `dw` se construye desde `clean` como un esquema en estrella. Tiene tres tablas de hechos que comparten dimensiones ([`sql/dw/01_modelo.sql`](../sql/dw/01_modelo.sql)). Las pruebas están en [`tests/pruebas_modelo.sql`](../tests/pruebas_modelo.sql).

```powershell
Get-Content sql\dw\01_modelo.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda -v ON_ERROR_STOP=1 -q
Get-Content tests\pruebas_modelo.sql -Raw | docker compose exec -T db psql -U mesa -d mesa_ayuda
```

La construcción tarda unos 4 segundos y se puede repetir: el script borra y recrea `dw`. **Resultado de las pruebas: 28 de 28 en OK.**

## Diagrama

```mermaid
erDiagram
    dim_fecha ||--o{ fact_incidente : fecha_apertura_key
    dim_hora ||--o{ fact_incidente : hora_apertura
    dim_prioridad ||--o{ fact_incidente : prioridad_key
    dim_grupo ||--o{ fact_incidente : grupo_key
    dim_resolutor ||--o{ fact_incidente : resolutor_key
    dim_categoria ||--o{ fact_incidente : categoria_key
    dim_sintoma ||--o{ fact_incidente : sintoma_key
    dim_ubicacion ||--o{ fact_incidente : ubicacion_key
    dim_canal ||--o{ fact_incidente : canal_key
    fact_incidente ||--o{ fact_tramo : incidente_key
    dim_estado ||--o{ fact_tramo : estado_key
    dim_grupo ||--o{ fact_tramo : grupo_key
    dim_prioridad ||--o{ fact_tramo : prioridad_key
    dim_fecha ||--o{ fact_tramo : fecha_inicio_key
    dim_fecha ||--o{ fact_backlog_diario : fecha_key
    dim_prioridad ||--o{ fact_backlog_diario : prioridad_key

    fact_incidente {
        int incidente_key PK
        text incidente
        int fecha_apertura_key FK
        int prioridad_key FK
        int grupo_key FK
        numeric horas_resolucion
        boolean cumple_sla
        int reasignaciones
        int reaperturas
        int n_grupos
    }
    fact_tramo {
        int incidente_key PK
        int tramo PK
        int estado_key FK
        int grupo_key FK
        int resolutor_key FK
        int prioridad_key FK
        timestamp inicio
        timestamp fin
        numeric horas
    }
    fact_backlog_diario {
        int fecha_key PK
        int prioridad_key PK
        int abiertos
        int resueltos
        int backlog_fin_dia
    }
```

## Tablas de hechos

| Tabla | Grano | Filas | Responde a |
|---|---|---:|---|
| `fact_incidente` | Un incidente, con sus atributos finales | 24,918 | MTTR, % SLA, reasignaciones y reaperturas (P1, P3, P4) |
| `fact_tramo` | Un tramo continuo con el mismo estado y el mismo grupo dentro de un incidente | 109,515 | Tiempo por etapa y por grupo, traspasos (P1, P2, P3) |
| `fact_backlog_diario` | Fecha × prioridad | 2,848 | Entradas, salidas y backlog al cierre del día (P5) |

### Cómo se arma `fact_tramo`

1. Se ordenan los eventos de cada incidente por `seq` y se marca un tramo nuevo cuando cambia el estado o el grupo (*gaps and islands* con `LAG` y una suma acumulada).
2. Cada tramo empieza en su primer evento y termina en el primer evento del tramo siguiente (`LEAD`). El primer tramo empieza en `opened_at`.
3. El último tramo siempre es Closed y dura 0 horas. Así la suma de horas de un incidente es exactamente su duración total.

Cada tramo guarda el grupo, el resolutor y la prioridad que tenía **en ese momento**, no los finales. Por eso el análisis de grupos (P2) puede atribuir la espera al grupo que la tuvo.

### Cómo se calcula `fact_backlog_diario`

Un incidente está en el backlog desde `opened_at` hasta `resolved_at`. Si nunca se resolvió, hasta `closed_at`. Como la salida nunca ocurre antes de la apertura, el backlog al final del día es la suma acumulada de abiertos menos resueltos. Una prueba lo compara con el conteo directo de un día.

## Dimensiones

| Dimensión | Filas | Notas |
|---|---:|---|
| `dim_fecha` | 356 | Del 29 feb 2016 al último evento, con mes, semana ISO y fin de semana |
| `dim_hora` | 24 | Marca de horario laboral (8 a 17 h) |
| `dim_prioridad` | 8 | Combinación impacto × urgencia, con la prioridad derivada y su nivel (1–4) |
| `dim_estado` | 8 | Tipo de etapa: Entrada, Trabajo, Espera (4 estados Awaiting), Resuelto, Cerrado |
| `dim_grupo` | 79 | Incluye «Sin asignar» con su marca |
| `dim_resolutor` | 235 | Incluye «Sin resolutor» |
| `dim_categoria` | 338 | Categoría y subcategoría |
| `dim_sintoma` | 398 | Incluye «Sin síntoma» |
| `dim_ubicacion` | 225 | |
| `dim_canal` | 5 | |

## Casos conocidos

| Caso | Valor | Tratamiento |
|---|---:|---|
| Primer tramo que empieza antes de `opened_at` | 5 | Son los incidentes del 29 feb 2016 de la fase 4. El tramo arranca en el primer evento |
| Tramos Closed intermedios | 12 | Incidentes reabiertos después de cerrarse. El tiempo en Closed antes de reabrir (3,548 horas en total) queda en el tipo «Cerrado» y no cuenta como trabajo ni espera |
| Último tramo con varios eventos Closed | 45 | El tramo termina en el primer Closed. `closed_at` toma el último, así que difiere en estos casos |
| `resolved_at` distinto del último tramo Resolved | 505 | `resolved_at` es el valor que registra el sistema y es la base del MTTR. Los tramos sirven para repartir el tiempo, no para redefinir la resolución |

## Primera lectura del tiempo por etapa

Horas acumuladas en los tramos, sin contar Resolved (espera del cierre automático) ni Closed:

| Estado | % del tiempo | Mediana por tramo (h) |
|---|---:|---:|
| Active | 34.4 | 2.8 |
| Awaiting User Info | 30.0 | 55.1 |
| New | 26.4 | 1.6 |
| Awaiting Vendor | 6.6 | 594.8 |
| Awaiting Problem | 2.3 | 72.0 |
| Awaiting Evidence | 0.3 | 193.7 |

Las esperas externas suman casi el 40 % del tiempo. La espera por información del usuario es tan grande como el trabajo activo. La fase 6 lo desglosa por grupo y prioridad.
