"""Genera el dashboard de Power BI (formato PBIP: modelo TMDL + reporte PBIR) desde resultados/*.csv.

Uso (desde la raíz del repo):
    python -I src/generar_pbip.py                      # ruta de ejemplo en el parámetro RutaResultados
    python -I src/generar_pbip.py --ruta "C:\\...\\resultados\\" --salida <carpeta>

El modelo lee los CSV que escribe src/exportar_analisis.py. Los tipos de cada columna se infieren
del CSV; las columnas pct_* se convierten a fracción y se muestran como porcentaje.
"""
import argparse
import csv
import json
import pathlib
import re
import shutil
import uuid

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTADOS = ROOT / "resultados"
NOMBRE = "mesa_ayuda"
RUTA_EJEMPLO = "C:\\ruta\\a\\analisis-mesa-ayuda\\resultados\\"
NS = uuid.UUID("6f1c2b0e-8a4d-4c39-9f57-1d2e3a4b5c6d")

# Paleta (ver docs/07_dashboard.md)
TEXTO, TEXTO2, BORDE = "#1B2436", "#5B6577", "#E3E7EE"
# Paleta unificada (lienzo «Tablero mesa de ayuda · paleta unificada»): un color, un significado,
# igual en las cinco páginas. Azul = tiempo, volumen y trabajo; índigo = cumplimiento de SLA;
# coral = espera o riesgo (nunca una serie neutra). Índigo y azul nunca comparten gráfico.
AZUL, VIOLETA, CORAL = "#3A6FE0", "#6A4FD8", "#E2555A"
AZUL_CLARO, AZUL_OSCURO = "#8FADF0", "#1F3F8F"
VIOLETA_CLARO = "#BDB0F1"
CORAL_CLARO, CORAL_OSCURO, CORAL_PROFUNDO = "#F2A7A9", "#A8323A", "#7A1F26"
GRIS_REF = "#9AA3B2"  # promedios y referencias
# Rampa secuencial de un solo tono (claro -> oscuro) para categorías ordenadas y el mapa de calor.
RAMPA_AZUL = ["#C6D6F8", "#8FADF0", "#5E89E8", "#3A6FE0", "#2F5FCC", "#1F3F8F"]
CALOR_MIN, CALOR_MAX = "#F5F8FE", "#6F95EA"  # máximo claro: el texto oscuro de la celda mantiene ≥ 4.5:1
CATEGORICA = [AZUL, VIOLETA, CORAL, AZUL_CLARO, AZUL_OSCURO, VIOLETA_CLARO, CORAL_OSCURO, CORAL_CLARO]
FONDO = "#F3F5F9"

# Ícono de tarjeta: (fondo del recuadro, trazo) según la familia de la métrica.
FAMILIAS = {"azul": ("#E8EFFD", AZUL), "indigo": ("#EEEAFB", VIOLETA), "coral": ("#FDECEC", CORAL)}
ICONOS = {
    "ticket": '<path d="M4 7a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-2a2 2 0 0 0 0-4z"/><path d="M14 5v14"/>',
    "reloj": '<circle cx="12" cy="12" r="8"/><path d="M12 8v4l3 2"/>',
    "tendencia": '<path d="M4 17l6-6 4 4 6-7"/><path d="M14 8h6v6"/>',
    "check": '<circle cx="12" cy="12" r="8"/><path d="M8.5 12.5l2.5 2.5 4.5-5"/>',
    "flechas": '<path d="M4 7h12l-3-3"/><path d="M20 17H8l3 3"/>',
    "grupos": '<circle cx="9" cy="9" r="3"/><path d="M3.5 19a5.5 5.5 0 0 1 11 0"/><circle cx="17" cy="10" r="2.5"/><path d="M15.5 14.6A4.5 4.5 0 0 1 21 19"/>',
    "pareto": '<path d="M4 20V10M10 20V6M16 20v-6"/><path d="M3 20h18"/>',
    "alerta": '<path d="M12 4l9 16H3z"/><path d="M12 10v4M12 17v.01"/>',
    "pausa": '<circle cx="12" cy="12" r="8"/><path d="M10 9v6M14 9v6"/>',
    "reabrir": '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v5h-5"/>',
    "multiplica": '<path d="M7 7l10 10M17 7L7 17"/>',
    "pico": '<path d="M3 12h4l3-7 4 14 3-7h4"/>',
    "calendario": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M9 3v4M15 3v4"/>',
    "pila": '<path d="M12 4l8 4-8 4-8-4z"/><path d="M4 12l8 4 8-4"/><path d="M4 16l8 4 8-4"/>',
}


def icono_svg(nombre, familia="azul"):
    tinte, trazo = FAMILIAS[familia]
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" viewBox="0 0 40 40">'
            f'<rect width="40" height="40" rx="10" fill="{tinte}"/>'
            f'<g transform="translate(8 8)" fill="none" stroke="{trazo}" stroke-width="1.75" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONOS[nombre]}</g></svg>')


# Retícula (lienzo 1280 x 720): márgenes de 24 px, separación de 12 px entre recuadros.
# Título de página y=12 h=56; tarjetas y=80 h=88; contenido de y=180 a y=708 (margen inferior 12).
# Escala tipográfica: título de página 20 / subtítulo 10; título de gráfico 12 / subtítulo 10;
# valor de tarjeta 22 / etiqueta 10; notas 12 / 10; ejes, leyendas, etiquetas de datos, tablas y mapa de calor 9.
FS_EJE, FS_TITULO, FS_SUB = "9D", "11D", "8D"
PADDING = {"top": "10D", "bottom": "10D", "left": "14D", "right": "14D"}


def tag(*partes):
    """lineageTag estable: el mismo nombre siempre produce el mismo GUID."""
    return str(uuid.uuid5(NS, "/".join(partes)))


def q(nombre):
    """Nombre TMDL: entre comillas simples si tiene espacios o símbolos."""
    return nombre if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", nombre) else "'" + nombre.replace("'", "''") + "'"


# ----------------------------------------------------------------------------- modelo
def inferir(valores):
    v = [x for x in valores if x != ""]
    if v and all(x in ("t", "f") for x in v):
        return "logical"
    if v and all(re.fullmatch(r"\d{4}-\d{2}-\d{2}", x) for x in v):
        return "date"
    if v and all(re.fullmatch(r"-?\d+", x) for x in v):
        return "int"
    if v and all(re.fullmatch(r"-?\d+(\.\d+)?", x) for x in v):
        return "double"
    return "text"


TIPOS = {  # tipo inferido -> (dataType TMDL, tipo M, formato, summarizeBy)
    "logical": ("boolean", "type logical", None, "none"),
    "date": ("dateTime", "type date", "yyyy-mm-dd", "none"),
    "int": ("int64", "Int64.Type", "#,0", "sum"),
    "double": ("double", "type number", "#,0.0", "sum"),
    "text": ("string", "type text", None, "none"),
}

# Columnas que se ordenan por otra, columnas extra calculadas en M y columnas ocultas.
ORDEN = {
    "p1_tiempo_por_estado": {"estado": "orden", "estado_corto": "orden"},
    "p3_reasignaciones": {"reasignaciones": "orden", "tramo": "orden"},
    "p5_demanda_dia_hora": {"dia": "dia_semana"},
    "p5_backlog_diario": {"dia": "dia_semana"},
    "p5_dia_semana": {"dia": "dia_semana"},
}
EXTRA = {
    "p1_tiempo_por_estado": [("estado_corto", 'each if Text.StartsWith([estado], "Awaiting ") then "Esp. " & '
                              'Record.FieldOrDefault([User Info = "usuario", Vendor = "proveedor", Problem = "problema", '
                              'Evidence = "evidencia"], Text.AfterDelimiter([estado], "Awaiting "), [estado]) else [estado]', "text")],
    "p2_grupos": [("top10", "each [ranking] <= 10", "logical")],
    "p4_sla_factores": [("etiqueta", 'each [factor] & ": " & [valor]', "text")],
    "p3_reasignaciones": [("tramo", 'each if [orden] = 0 then "Sin reasignar" else if [orden] = 1 then "1 reasignación" else [reasignaciones] & " reasignaciones"', "text")],
}
OCULTAS = {"orden", "dia_semana"}
CLAVES = {"ranking", "hora", "orden", "dia_semana", "dias"}


def leer_csv(archivo):
    with open(archivo, encoding="utf-8", newline="") as f:
        filas = list(csv.reader(f))
    encabezado, datos = filas[0], filas[1:]
    return [(c, inferir([fila[i] for fila in datos])) for i, c in enumerate(encabezado)]


def tabla_tmdl(nombre, columnas):
    orden = ORDEN.get(nombre, {})
    lineas = [f"table {nombre}", f"\tlineageTag: {tag(nombre)}", ""]
    todas = columnas + [(c, t) for c, _, t in EXTRA.get(nombre, [])]
    for col, tipo in todas:
        dt, _, fmt, summ = TIPOS[tipo]
        if col.startswith("pct_"):
            dt, fmt, summ = "double", "0.0%", "none"
        elif col in CLAVES:
            fmt, summ = "0", "none"
        lineas.append(f"\tcolumn {q(col)}")
        lineas.append(f"\t\tdataType: {dt}")
        if col in OCULTAS:
            lineas.append("\t\tisHidden")
        if fmt:
            lineas.append(f"\t\tformatString: {fmt}")
        lineas.append(f"\t\tlineageTag: {tag(nombre, col)}")
        lineas.append(f"\t\tsummarizeBy: {summ}")
        lineas.append(f"\t\tsourceColumn: {col}")
        if col in orden:
            lineas.append(f"\t\tsortByColumn: {q(orden[col])}")
        lineas.append("")
    tipos_m = ", ".join('{"%s", %s}' % (c, TIPOS[t][1]) for c, t in columnas)
    logicas = ", ".join('"%s"' % c for c, t in columnas if t == "logical")
    pasos = [f'Origen = CargarCsv("{nombre}.csv", {{{tipos_m}}}, {{{logicas}}})']
    previo = "Origen"
    for i, (col, expr, tipo) in enumerate(EXTRA.get(nombre, []), 1):
        pasos.append(f'Extra{i} = Table.AddColumn({previo}, "{col}", {expr}, {TIPOS[tipo][1]})')
        previo = f"Extra{i}"
    lineas += [f"\tpartition {nombre} = m", "\t\tmode: import", "\t\tsource =", "\t\t\t\tlet"]
    lineas += ["\t\t\t\t    " + p + ("," if i < len(pasos) - 1 else "") for i, p in enumerate(pasos)]
    lineas += ["\t\t\t\tin", f"\t\t\t\t    {previo}", "", "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(lineas)


P1, P1E, P2 = "p1_resumen_tiempos", "p1_tiempo_por_estado", "p2_grupos"
P3R, P3A, P4, P4R = "p3_reasignaciones", "p3_reaperturas", "p4_sla_factores", "p4_resumen_factores"
P5H, P5B, P5D = "p5_demanda_dia_hora", "p5_backlog_diario", "p5_dia_semana"
TOTAL = f'{P1}[prioridad] = "Total"'
SIN_TOTAL = f'KEEPFILTERS({P1}[prioridad] <> "Total")'

# (carpeta, nombre, expresión DAX, formato)
MEDIDAS = [
    ("1 Resumen", "Incidentes", f"CALCULATE(SUM({P1}[incidentes]), {TOTAL})", "#,0"),
    ("1 Resumen", "MTTR mediana total (h)", f"CALCULATE(MAX({P1}[mttr_mediana_h]), {TOTAL})", "#,0.0"),
    ("1 Resumen", "MTTR p90 total (h)", f"CALCULATE(MAX({P1}[mttr_p90_h]), {TOTAL})", "#,0"),
    ("1 Resumen", "% SLA total", f"CALCULATE(MAX({P1}[pct_sla]), {TOTAL})", "0.0%"),
    ("1 Resumen", "% reasignados", f"CALCULATE(MAX({P1}[pct_reasignados]), {TOTAL})", "0.0%"),
    ("1 Resumen", "MTTR mediana (h)", f"CALCULATE(MAX({P1}[mttr_mediana_h]), {SIN_TOTAL})", "#,0.0"),
    ("1 Resumen", "% SLA", f"CALCULATE(MAX({P1}[pct_sla]), {SIN_TOTAL})", "0.0%"),
    ("1 Resumen", "% del tiempo de atención", f"SUM({P1E}[pct_tiempo])", "0.0%"),
    ("2 Grupos", "Grupos con tiempo", f"COUNTROWS({P2})", "#,0"),
    ("2 Grupos", "Horas de trabajo", f"SUM({P2}[horas_trabajo])", "#,0"),
    ("2 Grupos", "Horas de espera", f"SUM({P2}[horas_espera])", "#,0"),
    ("2 Grupos", "% del tiempo acumulado", f"MAX({P2}[pct_tiempo_acum])", "0.0%"),
    ("2 Grupos", "% tiempo en el 20 % de grupos",
     f"VAR n = ROUND(0.2 * COUNTROWS(ALL({P2})), 0) RETURN CALCULATE(MAX({P2}[pct_tiempo_acum]), {P2}[ranking] <= n)", "0.0%"),
    ("2 Grupos", "% tiempo del grupo con más horas", f"CALCULATE(MAX({P2}[pct_tiempo]), {P2}[ranking] = 1)", "0.0%"),
    ("2 Grupos", "% del tiempo en espera", f"DIVIDE(SUM({P2}[horas_espera]), SUM({P2}[horas_total]))", "0.0%"),
    ("3 Reasignaciones", "% horas en incidentes reasignados",
     f"1 - CALCULATE(SUM({P3R}[pct_horas_resolucion]), {P3R}[orden] = 0)", "0.0%"),
    ("3 Reasignaciones", "Incidentes por reasignaciones", f"SUM({P3R}[incidentes])", "#,0"),
    ("3 Reasignaciones", "% de incidentes", f"DIVIDE(SUM({P3R}[incidentes]), CALCULATE(SUM({P3R}[incidentes]), ALL({P3R})))", "0.0%"),
    ("3 Reasignaciones", "MTTR mediana por reasignaciones (h)", f"SUM({P3R}[mttr_mediana_h])", "#,0.0"),
    ("3 Reasignaciones", "% SLA por reasignaciones", f"SUM({P3R}[pct_sla])", "0.0%"),
    ("3 Reasignaciones", "Incidentes reabiertos", f"CALCULATE(SUM({P3A}[incidentes]), {P3A}[reabierto] = TRUE())", "#,0"),
    ("3 Reasignaciones", "Veces más lento si se reabre",
     f"DIVIDE(CALCULATE(MAX({P3A}[mttr_mediana_h]), {P3A}[reabierto] = TRUE()), CALCULATE(MAX({P3A}[mttr_mediana_h]), {P3A}[reabierto] = FALSE()))",
     "0.0\"x\""),
    ("4 SLA", "Brecha de SLA (pts)", f"SUM({P4R}[brecha_pts])", "0.0"),
    ("4 SLA", "% SLA por valor", f"SUM({P4}[pct_sla])", "0.0%"),
    ("5 Demanda", "Incidentes promedio por día", f"SUM({P5H}[promedio_por_dia])", "#,0.0"),
    ("5 Demanda", "Hora pico (promedio)", f"MAX({P5H}[promedio_por_dia])", "#,0.0"),
    ("5 Demanda", "Abiertos por día", f"SUM({P5D}[abiertos_prom])", "#,0.0"),
    ("5 Demanda", "Resueltos por día", f"SUM({P5D}[resueltos_prom])", "#,0.0"),
    ("5 Demanda", "Neto del lunes", f'CALCULATE(SUM({P5D}[neto_prom]), {P5D}[dia] = "Lun")', "+#,0.0;-#,0.0"),
    ("5 Demanda", "Backlog", f"SUM({P5B}[backlog_fin_dia])", "#,0"),
    ("5 Demanda", "Backlog crítico y alto", f"SUM({P5B}[backlog_critico_alto])", "#,0"),
    ("5 Demanda", "Backlog promedio abr-may",
     f"CALCULATE(AVERAGE({P5B}[backlog_fin_dia]), {P5B}[fecha] >= DATE(2016, 4, 1))", "#,0"),
]


def medidas_tmdl():
    lineas = ["table _Medidas", f"\tlineageTag: {tag('_Medidas')}", ""]
    for carpeta, nombre, expr, fmt in MEDIDAS:
        lineas += [f"\tmeasure {q(nombre)} = {expr}", f"\t\tformatString: {fmt}",
                   f"\t\tdisplayFolder: {carpeta}", f"\t\tlineageTag: {tag('_Medidas', nombre)}", ""]
    lineas += ["\tcolumn Columna", "\t\tdataType: string", "\t\tisHidden",
               f"\t\tlineageTag: {tag('_Medidas', 'Columna')}", "\t\tsummarizeBy: none", "\t\tsourceColumn: Columna", "",
               "\tpartition _Medidas = m", "\t\tmode: import", "\t\tsource = #table(type table [Columna = text], {})", "",
               "\tannotation PBI_ResultType = Table", ""]
    return "\n".join(lineas)


def expresiones_tmdl(ruta):
    return f'''/// Carpeta con los CSV de resultados/ (ruta absoluta, terminada en \\)
expression RutaResultados = "{ruta}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]
	lineageTag: {tag("RutaResultados")}

	annotation PBI_ResultType = Text

/// Lee un CSV de resultados/: tipos con cultura en-US, t/f a lógico, vacíos a null y columnas pct_* a fracción
expression CargarCsv =
		(archivo as text, tipos as list, logicas as list) as table =>
		let
		    Origen = Csv.Document(File.Contents(RutaResultados & archivo), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
		    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),
		    Vacios = Table.ReplaceValue(Encabezados, "", null, Replacer.ReplaceValue, Table.ColumnNames(Encabezados)),
		    ConLogicas = Table.TransformColumns(Vacios, List.Transform(logicas, (c) => {{c, each if _ = null then null else _ = "t", type logical}})),
		    Tipadas = Table.TransformColumnTypes(ConLogicas, List.Select(tipos, each not List.Contains(logicas, _{{0}})), "en-US"),
		    Porcentajes = List.Select(Table.ColumnNames(Tipadas), each Text.StartsWith(_, "pct_")),
		    Resultado = Table.TransformColumns(Tipadas, List.Transform(Porcentajes, (c) => {{c, each _ / 100, type number}}))
		in
		    Resultado
	lineageTag: {tag("CargarCsv")}

	annotation PBI_ResultType = Function
'''


# ----------------------------------------------------------------------------- reporte
def lit(v):
    return {"expr": {"Literal": {"Value": v}}}


def col(entidad, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entidad}}, "Property": prop}}


def med(prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": prop}}


def proy(campo, nombre=None):
    clase, cuerpo = next(iter(campo.items()))
    ent = cuerpo["Expression"]["SourceRef"]["Entity"]
    p = {"field": campo, "queryRef": f"{ent}.{cuerpo['Property']}", "nativeQueryRef": cuerpo["Property"]}
    if clase == "Column":
        p["active"] = True
    if nombre:
        p["displayName"] = nombre
    return p


def sin_encabezado():
    return {"visualHeader": [{"properties": {"show": lit("false")}}],
            "actionButtonSection": [{"properties": {"show": lit("false")}}]}


def titulo(texto, subtitulo=None):
    o = sin_encabezado()
    o["title"] = [{"properties": {"show": lit("true"), "text": lit(f"'{texto.upper()}'"),
                                  "fontSize": lit(FS_TITULO), "fontColor": color(TEXTO), "bold": lit("true")}}]
    o["subTitle"] = [{"properties": {"show": lit("true" if subtitulo else "false"),
                                     "fontSize": lit(FS_SUB), "fontColor": color(TEXTO2),
                                     **({"text": lit(f"'{subtitulo.upper()}'")} if subtitulo else {})}}]
    return o


def color(c):
    return {"solid": {"color": lit(f"'{c}'")}}


def filtro_igual(nombre, entidad, prop, valores):
    """Filtro de visual: entidad[prop] IN valores (literales ya formateados, p. ej. "'Sí'" o "true")."""
    return {"name": nombre, "field": col(entidad, prop), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "t", "Entity": entidad, "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "t"}}, "Property": prop}}],
                           "Values": [[{"Literal": {"Value": v}}] for v in valores]}}}]}}


ICONOS_USADOS = set()


class Pagina:
    def __init__(self, nombre, titulo_pagina, subtitulo):
        self.nombre, self.titulo, self.visuales = nombre, titulo_pagina, []
        self.texto(f"{nombre}_titulo", (24, 12, 1232, 56), [(titulo_pagina, True), (subtitulo, False)])

    def agregar(self, nombre, pos, visual, filtros=None, capa=False):
        x, y, w, h = pos
        z = len(self.visuales) * 1000
        v = {"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.15.0/schema.json",
             "name": nombre, "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
             "visual": visual}
        if filtros:
            v["filterConfig"] = {"filters": filtros}
        contenedor = visual.setdefault("visualContainerObjects", {})
        if capa:
            # Elemento encima de un recuadro: sin fondo, sombra, borde ni padding.
            contenedor["background"] = [{"properties": {"show": lit("false")}}]
            contenedor["dropShadow"] = [{"properties": {"show": lit("false")}}]
            contenedor["border"] = [{"properties": {"show": lit("false")}}]
            contenedor["padding"] = [{"properties": {k: lit("0D") for k in PADDING}}]
        elif not nombre.endswith("_titulo"):
            contenedor["padding"] = [{"properties": {k: lit(val) for k, val in PADDING.items()}}]
        self.visuales.append(v)

    def texto(self, nombre, pos, parrafos):
        """parrafos: lista de (texto, es_titulo). Un texto que empieza con '• ' es una viñeta."""
        ps = []
        for t, es_titulo in parrafos:
            estilo = {"fontWeight": "bold", "fontSize": "20pt", "color": TEXTO} if es_titulo else {"fontSize": "10pt", "color": TEXTO2}
            ps.append({"textRuns": [{"value": t, "textStyle": estilo}]})
        objs = sin_encabezado()
        objs["background"] = [{"properties": {"show": lit("false")}}]
        objs["dropShadow"] = [{"properties": {"show": lit("false")}}]
        self.agregar(nombre, pos, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps}}]},
                                   "visualContainerObjects": objs})

    def caja(self, nombre, pos, parrafos=None, capa=False):
        """Textbox: vacío = recuadro blanco con sombra; con párrafos y capa=True = texto encima de un recuadro."""
        ps = parrafos or [{"textRuns": [{"value": " "}]}]
        self.agregar(nombre, pos, {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": ps}}]},
                                   "visualContainerObjects": sin_encabezado()}, capa=capa)

    def notas(self, nombre, pos, encabezado, vinetas):
        """Franja de notas: recuadro, título a la izquierda y viñetas repartidas en dos columnas."""
        x, y, w, h = pos
        self.caja(nombre, pos)
        self.caja(f"{nombre}_tit", (x + 16, y + 14, 200, h - 28),
                  [{"textRuns": [{"value": encabezado.upper(), "textStyle": {"fontWeight": "bold", "fontSize": "11pt", "color": TEXTO}}]}],
                  capa=True)
        mitad = (len(vinetas) + 1) // 2
        ancho = (w - 232 - 16 - 24) // 2
        for i, grupo in enumerate((vinetas[:mitad], vinetas[mitad:])):
            ps = [{"textRuns": [{"value": "• " + v, "textStyle": {"fontSize": "10pt", "color": TEXTO2}}]} for v in grupo]
            self.caja(f"{nombre}_col{i + 1}", (x + 232 + i * (ancho + 24), y + 14, ancho, h - 28), ps, capa=True)

    def tarjetas(self, medidas, y=80):
        """medidas: lista de (medida, etiqueta, ícono[, familia]). Recuadro con ícono a la izquierda y,
        a su derecha, la etiqueta en mayúsculas sobre el valor. familia: azul (por omisión), indigo o coral."""
        ancho = (1232 - 12 * (len(medidas) - 1)) // len(medidas)
        for i, (m, etiqueta, icono, *resto) in enumerate(medidas):
            x, n = 24 + i * (ancho + 12), f"{self.nombre}_kpi{i + 1}"
            icono = f"{icono}_{resto[0] if resto else 'azul'}"
            ICONOS_USADOS.add(icono)
            self.caja(n, (x, y, ancho, 88))
            self.agregar(f"{n}_icono", (x + 18, y + 24, 40, 40), {
                "visualType": "image",
                "objects": {"general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {
                    "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": f"icono_{icono}.svg"}}}}}]},
                "visualContainerObjects": sin_encabezado()}, capa=True)
            self.caja(f"{n}_etiqueta", (x + 70, y + 16, ancho - 84, 20),
                      [{"textRuns": [{"value": etiqueta.upper(), "textStyle": {"fontWeight": "bold", "fontSize": "8pt", "color": TEXTO2}}],
                        "horizontalTextAlignment": "center"}], capa=True)
            self.agregar(f"{n}_valor", (x + 70, y + 36, ancho - 84, 40), {
                "visualType": "card",
                "query": {"queryState": {"Values": {"projections": [proy(med(m), etiqueta)]}}},
                "objects": {"labels": [{"properties": {"fontSize": lit("22D"), "color": color(TEXTO), "labelDisplayUnits": lit("1D")}}],
                            "categoryLabels": [{"properties": {"show": lit("false")}}]},
                "visualContainerObjects": sin_encabezado()}, capa=True)

    def barras(self, nombre, pos, tipo, categoria, valores, tit, sub=None, orden=None, colores=None,
               etiquetas=True, filtros=None, serie_colores=None):
        """valores: lista de (medida, nombre). colores: un color para todas las barras.
        serie_colores: {medida: color} para gráficos de varias series."""
        qs = {"Category": {"projections": [proy(categoria)]},
              "Y": {"projections": [proy(med(m), n) for m, n in valores]}}
        query = {"queryState": qs}
        if orden:
            campo, direccion = orden
            query["sortDefinition"] = {"sort": [{"field": campo, "direction": direccion}], "isDefaultSort": True}
        objs = {"labels": [{"properties": {"show": lit("true" if etiquetas else "false"), "color": color(TEXTO2),
                                           "fontSize": lit(FS_EJE)}}],
                "categoryAxis": [{"properties": {"fontSize": lit(FS_EJE)}}],
                "valueAxis": [{"properties": {"fontSize": lit(FS_EJE)}}],
                "legend": [{"properties": {"fontSize": lit(FS_EJE)}}]}
        puntos = []
        if colores:
            puntos.append({"properties": {"fill": color(colores)}})
        for m, c in (serie_colores or {}).items():
            puntos.append({"properties": {"fill": color(c)}, "selector": {"metadata": f"_Medidas.{m}"}})
        if puntos:
            objs["dataPoint"] = puntos
        self.agregar(nombre, pos, {"visualType": tipo, "query": query, "objects": objs,
                                   "visualContainerObjects": titulo(tit, sub)}, filtros)


def _dona(self, nombre, pos, categoria, medida, etiqueta, tit, sub, valores, colores):
    """Dona para partes de un total (<= 6 segmentos). valores: categorías en orden fijo;
    colores: un color por categoría, en el mismo orden."""
    assert len(valores) <= 6 and len(colores) == len(valores)
    puntos = []
    for v, c in zip(valores, colores):
        puntos.append({"properties": {"fill": color(c)}, "selector": {"data": [{"scopeId": {"Comparison": {
            "ComparisonKind": 0, "Left": categoria, "Right": {"Literal": {"Value": f"'{v}'"}}}}}]}})
    self.agregar(nombre, pos, {
        "visualType": "donutChart",
        "query": {"queryState": {"Category": {"projections": [proy(categoria)]},
                                 "Y": {"projections": [proy(med(medida), etiqueta)]}},
                  "sortDefinition": {"sort": [{"field": categoria, "direction": "Ascending"}], "isDefaultSort": True}},
        "objects": {"labels": [{"properties": {"show": lit("true"), "labelStyle": lit("'Category, percent of total'"),
                                               "color": color(TEXTO), "fontSize": lit(FS_EJE),
                                               "labelPrecision": lit("1L")}}],
                    "legend": [{"properties": {"show": lit("false")}}],
                    "centerValue": [{"properties": {"show": lit("false")}}],
                    "dataPoint": puntos},
        "visualContainerObjects": titulo(tit, sub)})


Pagina.dona = _dona


def construir_paginas():
    paginas = []

    # 1 · Resumen (P1)
    p = Pagina("Pagina1", "Resumen · tiempos y SLA",
               "24,918 incidentes de una mesa de ayuda (ServiceNow), mar–may 2016. MTTR = apertura → resolución, en horas.")
    p.tarjetas([("Incidentes", "Incidentes", "ticket"), ("MTTR mediana total (h)", "MTTR mediana (h)", "reloj"),
                ("MTTR p90 total (h)", "MTTR p90 (h)", "tendencia"), ("% SLA total", "Cumplimiento de SLA", "check", "indigo"),
                ("% reasignados", "Incidentes reasignados", "flechas")])
    prio = col(P1, "prioridad")
    p.barras("p1_mttr_prioridad", (24, 180, 380, 376), "clusteredBarChart", prio, [("MTTR mediana (h)", "MTTR mediana (h)")],
             "MTTR mediana por prioridad", "Mediana en horas", orden=(prio, "Ascending"), colores=AZUL)
    p.barras("p1_sla_prioridad", (416, 180, 380, 376), "clusteredBarChart", prio, [("% SLA", "% SLA")],
             "Cumplimiento de SLA por prioridad", "% de incidentes que cumplen el SLA", orden=(prio, "Ascending"), colores=VIOLETA)
    est = col(P1E, "estado_corto")
    p.dona("p1_estados", (808, 180, 448, 376), est, "% del tiempo de atención", "% del tiempo",
           "Dónde se va el tiempo de atención", "Sin Resolved (espera del cierre automático) ni Closed",
           ["New", "Active", "Esp. usuario", "Esp. proveedor", "Esp. problema", "Esp. evidencia"],
           [AZUL_CLARO, AZUL, CORAL, CORAL_OSCURO, CORAL_CLARO, CORAL_PROFUNDO])
    p.notas("p1_notas", (24, 568, 1232, 140), "Qué muestra esta página", [
        "La prioridad funciona al revés: los incidentes críticos tardan 16 veces más que los de prioridad baja (mediana) y casi ninguno cumple el SLA.",
        "Las esperas externas (Awaiting …) suman el 39 % del tiempo de atención; la espera de información del usuario (30 %) pesa casi lo mismo que el trabajo activo (34 %).",
        "New se lleva el 26 % del tiempo: los incidentes esperan a que alguien los tome (p90 de 75 h).",
        "La distribución tiene una cola muy larga (promedio 178 h contra mediana 22 h), por eso se usan mediana y p90."])
    paginas.append(p)

    # 2 · Grupos (P2)
    p = Pagina("Pagina2", "Grupos · dónde se atora el trabajo",
               "El tiempo de cada tramo se atribuye al grupo que tenía el incidente en ese momento. Solo tramos New, Active y Awaiting.")
    p.tarjetas([("Grupos con tiempo", "Grupos", "grupos"), ("% tiempo en el 20 % de grupos", "Tiempo en el 20 % de grupos", "pareto"),
                ("% tiempo del grupo con más horas", "Tiempo de Group 9", "alerta"), ("% del tiempo en espera", "Tiempo en espera", "pausa", "coral")])
    grupo = col(P2, "grupo")
    p.barras("p2_top10", (24, 180, 470, 528), "barChart", grupo,
             [("Horas de trabajo", "Trabajo (New + Active)"), ("Horas de espera", "Espera (Awaiting)")],
             "Los 10 grupos con más horas", "Trabajo y espera, en horas",
             orden=(med("Horas de trabajo"), "Descending"), etiquetas=False,
             serie_colores={"Horas de trabajo": AZUL, "Horas de espera": CORAL},
             filtros=[filtro_igual("f_top10", P2, "top10", ["true"])])
    rank = col(P2, "ranking")
    p.barras("p2_pareto", (506, 180, 750, 200), "lineChart", rank, [("% del tiempo acumulado", "% del tiempo acumulado")],
             "Pareto del tiempo de atención", "Grupos ordenados de más a menos horas",
             orden=(rank, "Ascending"), colores=AZUL, etiquetas=False)
    cols = [("grupo", "Grupo"), ("incidentes_atendidos", "Atendidos"), ("horas_total", "Horas"),
            ("pct_espera", "% espera"), ("mediana_h_por_incidente", "Mediana h/incidente"),
            ("incidentes_finales", "Cerrados"), ("pct_sla", "% SLA cerrados")]
    p.agregar("p2_tabla", (506, 392, 750, 316), {
        "visualType": "tableEx",
        "query": {"queryState": {"Values": {"projections": [proy(col(P2, c), n) for c, n in cols]}},
                  "sortDefinition": {"sort": [{"field": col(P2, "horas_total"), "direction": "Descending"}], "isDefaultSort": True}},
        "objects": {"values": [{"properties": {"fontSize": lit(FS_EJE)}}],
                    "columnHeaders": [{"properties": {"fontSize": lit(FS_EJE)}}]},
        "visualContainerObjects": titulo("Detalle de los 10 grupos con más horas", "Ordenados por horas de atención")},
        [filtro_igual("f_top10t", P2, "top10", ["true"])])
    paginas.append(p)

    # 3 · Reasignaciones (P3)
    p = Pagina("Pagina3", "Reasignaciones y reaperturas · el costo del ping-pong",
               "MTTR y SLA según cuántas veces se reasignó el incidente, y efecto de reabrirlo.")
    p.tarjetas([("% reasignados", "Incidentes reasignados", "flechas"), ("% horas en incidentes reasignados", "Horas en incidentes reasignados", "reloj"),
                ("Incidentes reabiertos", "Incidentes reabiertos", "reabrir"), ("Veces más lento si se reabre", "MTTR si se reabre", "multiplica", "coral")])
    re_ = col(P3R, "reasignaciones")
    p.barras("p3_mttr", (24, 180, 380, 376), "clusteredColumnChart", re_,
             [("MTTR mediana por reasignaciones (h)", "MTTR mediana (h)")],
             "MTTR mediana por reasignaciones", "Mediana en horas", orden=(re_, "Ascending"), colores=AZUL)
    p.barras("p3_sla", (416, 180, 380, 376), "clusteredColumnChart", re_, [("% SLA por reasignaciones", "% SLA")],
             "Cumplimiento de SLA por reasignaciones", "% de incidentes que cumplen el SLA", orden=(re_, "Ascending"), colores=VIOLETA)
    p.dona("p3_reparto", (808, 180, 448, 376), col(P3R, "tramo"), "% de incidentes", "% de incidentes",
           "Incidentes según número de reasignaciones", "% del total de incidentes",
           ["Sin reasignar", "1 reasignación", "2 reasignaciones", "3 reasignaciones", "4 reasignaciones", "5+ reasignaciones"],
           RAMPA_AZUL)
    p.notas("p3_notas", (24, 568, 1232, 140), "Qué muestra esta página", [
        "La primera reasignación es la más cara: lleva la mediana de 0.7 h a 42 h. Cada salto adicional suma de 40 a 60 h.",
        "Los incidentes reasignados son el 46 % del volumen, pero acumulan el 73 % de las horas de resolución.",
        "Con 5 o más reasignaciones el SLA cae al 14 %, contra 78 % de los que no se reasignan.",
        "Las reaperturas son pocas (275), pero multiplican la mediana por 11 y bajan el SLA al 24 %."])
    paginas.append(p)

    # 4 · SLA (P4)
    p = Pagina("Pagina4", "SLA · qué explica el incumplimiento",
               "Brecha entre el mejor y el peor valor de cada factor, solo con valores de al menos 100 incidentes.")
    fac = col(P4R, "factor")
    p.barras("p4_brecha", (24, 80, 380, 476), "clusteredBarChart", fac, [("Brecha de SLA (pts)", "Brecha (pts)")],
             "Brecha de SLA por factor", "Puntos porcentuales entre el mejor y el peor valor",
             orden=(med("Brecha de SLA (pts)"), "Descending"), colores=VIOLETA)
    eti = col(P4, "etiqueta")
    binarios = ["'Reasignado'", "'Varios grupos'", "'Cambio de prioridad'", "'Usa base de conocimiento'"]
    p.barras("p4_condiciones", (416, 80, 380, 476), "clusteredBarChart", eti, [("% SLA por valor", "% SLA")],
             "Cumplimiento de SLA por condición del incidente", "% que cumple el SLA, con y sin la condición", orden=(eti, "Ascending"), colores=VIOLETA,
             filtros=[filtro_igual("f_binarios", P4, "factor", binarios)])
    val = col(P4, "valor")
    p.barras("p4_grupos", (808, 80, 448, 476), "clusteredBarChart", val, [("% SLA por valor", "% SLA")],
             "Cumplimiento de SLA por grupo final", "Grupos con al menos 100 incidentes, de peor a mejor",
             orden=(med("% SLA por valor"), "Ascending"), colores=VIOLETA,
             filtros=[filtro_igual("f_grupo", P4, "factor", ["'Grupo final'"]),
                      filtro_igual("f_muestra", P4, "muestra_suficiente", ["true"])])
    p.notas("p4_notas", (24, 568, 1232, 140), "Qué muestra esta página", [
        "La prioridad es el factor que más separa el SLA (84 pts), pero Critical y High son solo 678 incidentes.",
        "En volumen pesan más el grupo y la reasignación: el 46 % se reasigna y su SLA cae de 78 % a 46 %.",
        "Cambiar la prioridad a mitad de camino hunde el SLA a 15 %.",
        "Consultar la base de conocimiento marca casos difíciles (27 % de SLA), no los causa.",
        "El canal no importa: el 99 % entra por teléfono."])
    paginas.append(p)

    # 5 · Demanda (P5)
    p = Pagina("Pagina5", "Demanda y backlog · cuándo se satura la mesa",
               "Periodo mar–may 2016. El backlog de inicios de marzo está subestimado porque el registro empieza el 29 feb.")
    p.tarjetas([("Hora pico (promedio)", "Incidentes en la hora pico (lun 9 h)", "pico"),
                ("Neto del lunes", "Neto del lunes (abiertos − resueltos)", "calendario", "coral"),
                ("Backlog promedio abr-may", "Backlog promedio abr–may", "pila")])
    dia, hora = col(P5H, "dia"), col(P5H, "hora")
    p.agregar("p5_calor", (24, 180, 796, 292), {
        "visualType": "pivotTable",
        "query": {"queryState": {"Rows": {"projections": [proy(dia, "Día")]},
                                 "Columns": {"projections": [proy(hora, "Hora")]},
                                 "Values": {"projections": [proy(med("Incidentes promedio por día"), "Incidentes por día")]}}},
        "objects": {"values": [{"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
            "Input": med("Incidentes promedio por día"),
            "FillRule": {"linearGradient2": {"min": {"color": {"Literal": {"Value": f"'{CALOR_MIN}'"}}},
                                             "max": {"color": {"Literal": {"Value": f"'{CALOR_MAX}'"}}},
                                             "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'asZero'"}}}}}}}}}}},
            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "_Medidas.Incidentes promedio por día"}},
            {"properties": {"fontSize": lit(FS_EJE)}}],
            "columnHeaders": [{"properties": {"fontSize": lit(FS_EJE)}}],
            "rowHeaders": [{"properties": {"fontSize": lit(FS_EJE)}}],
            "subTotals": [{"properties": {"rowSubtotals": lit("false"), "columnSubtotals": lit("false")}}],
            "grid": [{"properties": {"rowPadding": lit("1D")}}]},
        "visualContainerObjects": titulo("Incidentes abiertos por día y hora", "Promedio por día de cada tipo")})
    d = col(P5D, "dia")
    p.barras("p5_semana", (832, 180, 424, 292), "clusteredColumnChart", d,
             [("Abiertos por día", "Abiertos"), ("Resueltos por día", "Resueltos")],
             "Entradas y salidas por día de la semana", "Promedio diario", orden=(d, "Ascending"), etiquetas=False,
             serie_colores={"Abiertos por día": AZUL_OSCURO, "Resueltos por día": AZUL_CLARO})
    f = col(P5B, "fecha")
    p.barras("p5_backlog", (24, 484, 1232, 224), "lineChart", f,
             [("Backlog", "Backlog total"), ("Backlog crítico y alto", "Crítico y alto")],
             "Backlog al cierre de cada día", "Incidentes abiertos sin resolver", orden=(f, "Ascending"), etiquetas=False,
             serie_colores={"Backlog": AZUL, "Backlog crítico y alto": CORAL})
    paginas.append(p)
    return paginas


def tema():
    return {
        "name": "Mesa de ayuda · paleta unificada",
        "dataColors": CATEGORICA,
        "foreground": TEXTO, "foregroundNeutralSecondary": TEXTO2, "foregroundNeutralTertiary": GRIS_REF,
        "background": "#FFFFFF", "backgroundLight": FONDO, "backgroundNeutral": BORDE,
        "tableAccent": AZUL, "good": AZUL, "neutral": GRIS_REF, "bad": CORAL,
        "maximum": CALOR_MAX, "center": RAMPA_AZUL[1], "minimum": CALOR_MIN,
        "textClasses": {k: {"color": TEXTO} for k in ("callout", "title", "header", "label")},
        "visualStyles": {
            "page": {"*": {"background": [{"color": {"solid": {"color": FONDO}}, "transparency": 0}],
                           "outspace": [{"color": {"solid": {"color": FONDO}}, "transparency": 0}]}},
            "*": {"*": {"background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
                        "border": [{"show": False, "radius": 10}],
                        "dropShadow": [{"show": True, "color": {"solid": {"color": "#101828"}}, "transparency": 90,
                                        "preset": "Custom", "position": "Outer", "shadowBlur": 8,
                                        "shadowDistance": 2, "shadowSpread": 0, "angle": 90}]}},
            "textbox": {"*": {"border": [{"show": False}]}}}}


# ----------------------------------------------------------------------------- escritura
def escribir(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(contenido, str):
        contenido = json.dumps(contenido, ensure_ascii=False, indent=2)
    ruta.write_text(contenido, encoding="utf-8", newline="\n")


def plataforma(tipo):
    return {"$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {"type": tipo, "displayName": NOMBRE},
            "config": {"version": "2.0", "logicalId": tag("logicalId", tipo)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ruta", default=RUTA_EJEMPLO, help="valor del parámetro RutaResultados")
    ap.add_argument("--salida", default=str(ROOT / "dashboard"))
    args = ap.parse_args()
    salida = pathlib.Path(args.salida)
    sm, rp = salida / f"{NOMBRE}.SemanticModel", salida / f"{NOMBRE}.Report"
    for carpeta in (sm / "definition", rp / "definition"):
        if carpeta.exists():
            shutil.rmtree(carpeta)

    # Modelo
    tablas = sorted(p.stem for p in RESULTADOS.glob("p*.csv"))
    escribir(salida / f"{NOMBRE}.pbip", {"version": "1.0", "artifacts": [{"report": {"path": f"{NOMBRE}.Report"}}],
                                          "settings": {"enableAutoRecovery": True}})
    escribir(salida / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n**/DAXQueries/\n")
    escribir(sm / ".platform", plataforma("SemanticModel"))
    escribir(sm / "definition.pbism", {"version": "4.2", "settings": {}})
    escribir(sm / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1606\n\n")
    orden_q = ["_Medidas"] + tablas + ["RutaResultados", "CargarCsv"]
    escribir(sm / "definition" / "model.tmdl", "\n".join([
        "model Model", "\tculture: es-MX", "\tdefaultPowerBIDataSourceVersion: powerBI_V3", "\tsourceQueryCulture: es-MX",
        "\tdataAccessOptions", "\t\tlegacyRedirects", "\t\treturnErrorValuesAsNull", "",
        "annotation __PBI_TimeIntelligenceEnabled = 0", "",
        f"annotation PBI_QueryOrder = {json.dumps(orden_q, ensure_ascii=False)}", ""]
        + [f"ref table {t}" for t in ["_Medidas"] + tablas] + ["", ""]))
    escribir(sm / "definition" / "expressions.tmdl", expresiones_tmdl(args.ruta))
    escribir(sm / "definition" / "tables" / "_Medidas.tmdl", medidas_tmdl())
    for t in tablas:
        escribir(sm / "definition" / "tables" / f"{t}.tmdl", tabla_tmdl(t, leer_csv(RESULTADOS / f"{t}.csv")))

    # Reporte
    escribir(rp / ".platform", plataforma("Report"))
    escribir(rp / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOMBRE}.SemanticModel"}}})
    escribir(rp / "definition" / "version.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/versionMetadata/1.0.0/schema.json",
        "version": "2.0.0"})
    version = {"visual": "2.15.0", "report": "3.4.0", "page": "2.3.1"}
    paginas = construir_paginas()  # antes de report.json: registra los íconos usados
    escribir(rp / "definition" / "report.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/report/3.4.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "Fluent2-CY26SU11", "reportVersionAtImport": version, "type": "SharedResources"},
            "customTheme": {"name": "tema_mesa_ayuda.json", "reportVersionAtImport": version, "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "Fluent2-CY26SU11", "path": "BaseThemes/Fluent2-CY26SU11.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "tema_mesa_ayuda.json", "path": "tema_mesa_ayuda.json", "type": "CustomTheme"}]
                      + [{"name": f"icono_{i}.svg", "path": f"icono_{i}.svg", "type": "Image"} for i in sorted(ICONOS_USADOS)]}],
        "settings": {"useEnhancedTooltips": False, "filterPaneHiddenInEditMode": True},
        "linguisticSchemaSyncVersion": 2})
    recursos = rp / "StaticResources"
    escribir(recursos / "RegisteredResources" / "tema_mesa_ayuda.json", tema())
    for viejo in (recursos / "RegisteredResources").glob("icono_*.svg"):
        viejo.unlink()
    for i in sorted(ICONOS_USADOS):
        escribir(recursos / "RegisteredResources" / f"icono_{i}.svg", icono_svg(*i.rsplit("_", 1)))
    base = recursos / "SharedResources" / "BaseThemes" / "Fluent2-CY26SU11.json"
    base.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "dashboard" / "recursos" / "Fluent2-CY26SU11.json", base)

    escribir(rp / "definition" / "pages" / "pages.json", {
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
        "pageOrder": [p.nombre for p in paginas], "activePageName": paginas[0].nombre})
    for p in paginas:
        carpeta = rp / "definition" / "pages" / p.nombre
        escribir(carpeta / "page.json", {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json",
            "name": p.nombre, "displayName": p.titulo.split(" · ")[0], "displayOption": "FitToPage",
            "height": 720, "width": 1280})
        for v in p.visuales:
            escribir(carpeta / "visuals" / v["name"] / "visual.json", v)
    print(f"PBIP generado en {salida}: {len(tablas)} tablas, {len(MEDIDAS)} medidas, "
          f"{len(paginas)} páginas, {sum(len(p.visuales) for p in paginas)} visuales")


if __name__ == "__main__":
    main()
