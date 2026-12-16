# Fase 7 · Dashboard (Power BI)

El dashboard está en [`dashboard/`](../dashboard/) como proyecto de Power BI (`.pbip`). El modelo (TMDL) y cada visual (PBIR) se guardan como texto, así que se pueden revisar en git. Lee los CSV de `resultados/`, por lo que se abre sin levantar la base de datos.

Todo el proyecto se genera con [`src/generar_pbip.py`](../src/generar_pbip.py): las tablas, los tipos de columna, las 30 medidas DAX, el tema y los 38 visuales. Para cambiar el dashboard se edita el script y se vuelve a generar. No hace falta editar los JSON a mano.

```powershell
.venv\Scripts\python -I src\generar_pbip.py
```

## Abrir

1. Abrir `dashboard/mesa_ayuda.pbip` en Power BI Desktop.
2. Ir a *Transformar datos → Editar parámetros* y poner en `RutaResultados` la ruta absoluta de `resultados\`, terminada en `\`. Otra opción es generar el proyecto con `--ruta "C:\...\resultados\"`.
3. Pulsar *Actualizar*.

## Páginas

### 1 · Resumen (P1)

KPIs globales (incidentes, MTTR mediana y p90, % SLA, % reasignados). También muestra el MTTR y el SLA por prioridad, y el reparto del tiempo de atención por estado.

![Resumen](../dashboard/capturas/01_resumen.jpg)

### 2 · Grupos (P2)

Los 10 grupos con más horas, separadas en trabajo y espera. Incluye la curva de Pareto del tiempo y una tabla de detalle con los incidentes atendidos y cerrados, la mediana por incidente y el SLA.

![Grupos](../dashboard/capturas/02_grupos.jpg)

### 3 · Reasignaciones y reaperturas (P3)

MTTR mediana y % SLA según el número de reasignaciones, y cuánto más lento es un incidente reabierto.

![Reasignaciones y reaperturas](../dashboard/capturas/03_reasignaciones.jpg)

### 4 · SLA (P4)

Brecha de SLA por factor, SLA por condición del incidente (reasignado, varios grupos, cambio de prioridad, uso de la base de conocimiento) y SLA por grupo final, de peor a mejor.

![SLA](../dashboard/capturas/04_sla.jpg)

### 5 · Demanda y backlog (P5)

Mapa de calor día × hora con el promedio de incidentes por día, backlog al cierre de cada día (total y crítico/alto), y entradas y salidas por día de la semana.

![Demanda y backlog](../dashboard/capturas/05_demanda_backlog.jpg)

## Modelo

| Tabla | Origen | Uso |
|---|---|---|
| `p1_…` a `p5_…` | Un CSV de `resultados/` cada una | Hechos ya agregados por las vistas `analisis` |
| `_Medidas` | Ninguno (tabla vacía) | 30 medidas DAX, en una carpeta por página |

No hay relaciones: cada visual usa una sola tabla, porque las vistas de SQL ya traen el grano que necesita. Las columnas de texto que tienen orden propio (estado, número de reasignaciones, día de la semana) se ordenan con una columna oculta (`orden`, `dia_semana`).

Al cargar, la función `CargarCsv` lee cada archivo con formato `en-US`, convierte `t`/`f` en lógicos y pasa las columnas `pct_*` a fracción, con formato de porcentaje. En Power Query se agregan dos columnas calculadas:
- `p2_grupos[top10]`: filtra los 10 grupos con más horas.
- `p4_sla_factores[etiqueta]`: une factor y valor, por ejemplo «Reasignado: Sí».

Reglas de las medidas:
- Los KPIs globales leen la fila `Total` de `p1_resumen_tiempos`. Las medidas por prioridad la excluyen con `KEEPFILTERS`.
- `% tiempo en el 20 % de grupos` toma el Pareto acumulado en el grupo número `ROUND(0.2 × 79) = 16`.
- Los porcentajes vienen calculados desde SQL y nunca se promedian entre filas.

**Validación:** el proyecto se abrió en Power BI Desktop, se actualizó y se revisaron las 5 páginas. Las cifras coinciden con SQL: 24,918 incidentes, MTTR mediana de 22.1 h, % SLA de 63.4 %, 72.9 % del tiempo en el 20 % de los grupos, 72.6 % de las horas en incidentes reasignados y backlog promedio de 1,389.

## Color

- Tema claro propio (`tema_mesa_ayuda.json`): texto azul marino `#1D3557` sobre fondo `#F7F9FB` y tarjetas blancas con borde `#DCE3E8`.
- **Azul `#457B9D`** para tiempos y trabajo. **Rojo `#E63946`** para SLA, espera y lo que se acumula: entradas y backlog crítico.
- Cuando un gráfico compara dos series, siempre se usan azul y rojo, con leyenda y etiquetas de datos en gris.
- El mapa de calor usa una sola escala, de casi blanco a azul.
