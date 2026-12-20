# Fase 7 · Dashboard (Power BI)

El dashboard está en [`dashboard/`](../dashboard/) como proyecto de Power BI (`.pbip`). El modelo (TMDL) y cada visual (PBIR) se guardan como texto, así que se pueden revisar en git. Lee los CSV de `resultados/`, por lo que se abre sin levantar la base de datos.

Todo el proyecto se genera con [`src/generar_pbip.py`](../src/generar_pbip.py): las tablas, los tipos de columna, las 32 medidas DAX, el tema, los 14 íconos y los 96 visuales. Para cambiar el dashboard se edita el script y se vuelve a generar. No hace falta editar los JSON a mano.

```powershell
.venv\Scripts\python -I src\generar_pbip.py
```

## Abrir

1. Abrir `dashboard/mesa_ayuda.pbip` en Power BI Desktop.
2. Ir a *Transformar datos → Editar parámetros* y poner en `RutaResultados` la ruta absoluta de `resultados\`, terminada en `\`. Otra opción es generar el proyecto con `--ruta "C:\...\resultados\"`.
3. Pulsar *Actualizar*.

## Páginas

### 1 · Resumen (P1)

KPIs globales (incidentes, MTTR mediana y p90, % SLA, % reasignados). También muestra el MTTR y el SLA por prioridad, y el reparto del tiempo de atención por estado (dona).

![Resumen](../dashboard/capturas/01_resumen.jpg)

### 2 · Grupos (P2)

Los 10 grupos con más horas, separadas en trabajo y espera. Incluye la curva de Pareto del tiempo y una tabla de detalle con los incidentes atendidos y cerrados, la mediana por incidente y el SLA.

![Grupos](../dashboard/capturas/02_grupos.jpg)

### 3 · Reasignaciones y reaperturas (P3)

MTTR mediana y % SLA según el número de reasignaciones, cuánto más lento es un incidente reabierto y el reparto de incidentes por número de reasignaciones (dona).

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
| `_Medidas` | Ninguno (tabla vacía) | 32 medidas DAX, en una carpeta por página |

No hay relaciones: cada visual usa una sola tabla, porque las vistas de SQL ya traen el grano que necesita. Las columnas de texto que tienen orden propio (estado, número de reasignaciones, día de la semana) se ordenan con una columna oculta (`orden`, `dia_semana`).

Al cargar, la función `CargarCsv` lee cada archivo con formato `en-US`, convierte `t`/`f` en lógicos y pasa las columnas `pct_*` a fracción, con formato de porcentaje. En Power Query se agregan dos columnas calculadas:
- `p2_grupos[top10]`: filtra los 10 grupos con más horas.
- `p4_sla_factores[etiqueta]`: une factor y valor, por ejemplo «Reasignado: Sí».
- `p3_reasignaciones[tramo]`: texto para la dona, por ejemplo «Sin reasignar» o «2 reasignaciones».
- `p1_tiempo_por_estado[estado_corto]`: nombre corto para la dona, por ejemplo «Esp. usuario» en lugar de «Awaiting User Info».

Reglas de las medidas:
- Los KPIs globales leen la fila `Total` de `p1_resumen_tiempos`. Las medidas por prioridad la excluyen con `KEEPFILTERS`.
- `% tiempo en el 20 % de grupos` toma el Pareto acumulado en el grupo número `ROUND(0.2 × 79) = 16`.
- Los porcentajes vienen calculados desde SQL y nunca se promedian entre filas.

**Validación:** el proyecto se abrió en Power BI Desktop, se actualizó y se revisaron las 5 páginas. Las cifras coinciden con SQL: 24,918 incidentes, MTTR mediana de 22.1 h, % SLA de 63.4 %, 72.9 % del tiempo en el 20 % de los grupos, 72.6 % de las horas en incidentes reasignados y backlog promedio de 1,389.

## Componentes

- **Tarjetas de KPI:** cada una son cuatro visuales superpuestos: un recuadro blanco con sombra (textbox vacío), un ícono SVG a la izquierda (visual de imagen; los 14 íconos los genera el script y se registran como recursos del reporte), la etiqueta en mayúsculas arriba y el valor (tarjeta sin etiqueta) debajo. Etiqueta y valor van centrados en el espacio a la derecha del ícono, porque la tarjeta clásica no permite alinear el valor a la izquierda.
- **Franja de notas:** en las páginas 1, 3 y 4, un recuadro de 1232 × 140 al pie con el título a la izquierda y las viñetas repartidas en dos columnas. Así no queda espacio vacío en la caja.
- **Recuadros:** sin borde, esquinas de 10 px y sombra suave (`#101828` al 10 %, desenfoque 8, distancia 2). Los elementos superpuestos (íconos, etiquetas, textos de la franja) no llevan fondo, sombra ni padding.

## Retícula y tipografía

Todas las páginas usan la misma retícula sobre un lienzo de 1280 × 720. El generador la comprueba: ningún visual se sale de los márgenes ni se solapa con otro.

| Elemento | Posición y tamaño |
|---|---|
| Márgenes laterales | 24 px |
| Separación entre recuadros | 12 px, horizontal y vertical |
| Título de página | y = 12, alto 56 |
| Fila de tarjetas | y = 80, alto 88 |
| Área de contenido | de y = 180 a y = 708 (12 px de margen inferior); con franja de notas, gráficos de y = 180 a 556 y franja de 568 a 708 |
| Padding interno de cada recuadro | 10 px arriba y abajo, 14 px a los lados |

| Texto | Tamaño |
|---|---|
| Título / subtítulo de página | 20 pt negrita / 10 pt |
| Título / subtítulo de gráfico | 11 pt negrita / 8 pt, en mayúsculas (todos los gráficos llevan subtítulo, así los títulos de una fila quedan alineados) |
| Valor / etiqueta de tarjeta | 22 pt / 8 pt negrita en mayúsculas |
| Encabezado / texto de notas | 11 pt negrita en mayúsculas / 10 pt |
| Ejes, leyendas, etiquetas de datos, tablas y mapa de calor | 9 pt |

Colores de texto: títulos y valores en `#1B2436`, subtítulos, notas y etiquetas en `#5B6577`.

## Donas

Solo dos gráficos son donas: los que muestran **partes de un total** con 6 segmentos como máximo.
- Reparto del tiempo de atención por estado (página 1).
- Reparto de incidentes por número de reasignaciones (página 3).

El MTTR, el SLA, la brecha por factor y las entradas por día comparan magnitudes y no suman un total, así que siguen como barras: en una dona esas comparaciones serían engañosas. Las donas muestran el nombre y el porcentaje en cada segmento, sin leyenda ni valor central. Los estados llevan nombres cortos («Esp. usuario», «Esp. proveedor»…) para que las etiquetas no se corten. Los segmentos muy pequeños (Esp. problema 2.3 % y Esp. evidencia 0.3 %) quedan sin etiqueta para que no se encimen. La dona de reasignaciones muestra dos decimales: Power BI no aplica la precisión de un decimal a ese porcentaje.

## Color

Paleta unificada (16 dic 2026): parte de la página 1 y le da a cada color un solo significado, igual en las cinco páginas. Reemplaza a la «referencia afinada», cuyos tonos variaban entre páginas (por ejemplo, «Abiertos» en rojo o la brecha de SLA en azul). Referencia visual en el lienzo «Tablero mesa de ayuda · paleta unificada».

| Base | Color | Uso |
|---|---|---|
| Fondo | `#F3F5F9` | Lienzo de la página |
| Recuadros | `#FFFFFF` sin borde, con sombra suave | Tarjetas y gráficos |
| Texto | `#1B2436` | Títulos y valores |
| Texto secundario | `#5B6577` | Subtítulos, notas, etiquetas |
| Referencia | `#9AA3B2` | Promedios y valores neutros del tema |

| Datos | Color | Significado |
|---|---|---|
| Azul | `#3A6FE0` | Tiempo, volumen y trabajo (MTTR, pareto, trabajo, backlog total) |
| Índigo | `#6A4FD8` | Cumplimiento de SLA (incluida la brecha de SLA por factor) |
| Coral | `#E2555A` | Espera o riesgo (Awaiting, backlog crítico y alto, reaperturas) |

- Índigo y azul nunca comparten gráfico. Rojo/coral nunca para una serie neutra: entradas y salidas usan dos azules (abiertos `#1F3F8F`, resueltos `#8FADF0`).
- Íconos de las tarjetas con el color de su familia: índigo en el SLA, coral en tiempo en espera, MTTR si se reabre y neto del lunes; azul en el resto.
- Dona de estados: azules para el trabajo (New `#8FADF0`, Active `#3A6FE0`) y solo corales para las esperas (`#E2555A`, `#A8323A`, `#F2A7A9`, `#7A1F26`).
- Dona de reasignaciones: rampa azul de claro a oscuro (`#C6D6F8` → `#1F3F8F`). Mapa de calor: de `#F5F8FE` a `#6F95EA`; el máximo es claro para que el texto oscuro de la celda mantenga al menos 4.5:1.
- Bueno, neutral y malo del tema: azul, gris de referencia y coral; ningún gráfico usa verde, amarillo ni rojo.

Estilo de títulos, también de la referencia: títulos de gráfico en mayúsculas y negrita (11 pt), subtítulos en mayúsculas (8 pt, texto secundario) y etiquetas de tarjeta en mayúsculas (9 pt).
