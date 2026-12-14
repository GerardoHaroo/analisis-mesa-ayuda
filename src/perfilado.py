"""Perfilado del registro de eventos de la mesa de ayuda (UCI 498).

Uso: .venv/Scripts/python src/perfilado.py [ruta_csv] [ruta_salida_md]
Genera un reporte Markdown con: tamaño, nulos/distintos por columna, rangos de
fechas, distribuciones categóricas y chequeos de consistencia por incidente.
"""
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
csv = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw/incident_event_log.csv")
out = Path(sys.argv[2] if len(sys.argv) > 2 else "resultados/02_perfilado.md")

FECHAS = ["opened_at", "sys_created_at", "sys_updated_at", "resolved_at", "closed_at"]
CATEG = ["incident_state", "active", "made_sla", "contact_type", "impact", "urgency",
         "priority", "knowledge", "u_priority_confirmation", "notify", "closed_code"]

df = pd.read_csv(csv, dtype=str, na_values=["?"], keep_default_na=False)
L = []  # líneas del reporte


def p(s=""):
    L.append(s)


def pct(a, b):
    return f"{100 * a / b:.1f} %" if b else "-"


n, inc = len(df), df["number"].nunique()
p("# Perfilado · incident_event_log.csv\n")
p(f"- Eventos (filas): **{n:,}** · Incidentes: **{inc:,}** · Columnas: **{df.shape[1]}**")
p(f"- Filas duplicadas exactas: **{df.duplicated().sum():,}**")
ev = df.groupby("number").size()
p(f"- Eventos por incidente: mediana {ev.median():.0f}, p90 {ev.quantile(.9):.0f}, máx {ev.max()}\n")

# --- Columnas
p("## Columnas\n")
p("| Columna | Nulos (`?`) | % nulos | Distintos | Valor más frecuente |")
p("|---|---:|---:|---:|---|")
for c in df.columns:
    nn = df[c].isna().sum()
    top = df[c].mode(dropna=True)
    p(f"| {c} | {nn:,} | {pct(nn, n)} | {df[c].nunique():,} | {top.iat[0] if len(top) else '-'} |")

# --- Fechas
p("\n## Fechas (formato d/m/aaaa HH:MM)\n")
p("| Columna | No parseables (no nulas) | Mín | Máx |")
p("|---|---:|---|---|")
for c in FECHAS:
    d = pd.to_datetime(df[c], format="%d/%m/%Y %H:%M", errors="coerce")
    bad = (d.isna() & df[c].notna()).sum()
    df[c] = d
    p(f"| {c} | {bad:,} | {d.min()} | {d.max()} |")

# --- Categóricas
p("\n## Distribuciones categóricas (sobre eventos)\n")
for c in CATEG:
    vc = df[c].value_counts(dropna=False)
    p(f"**{c}**: " + " · ".join(f"{k}={v:,}" for k, v in vc.items()) + "\n")
for c in ["assignment_group", "category", "location", "assigned_to"]:
    p(f"- **{c}**: {df[c].nunique():,} valores distintos")

# --- Consistencia por incidente
p("\n## Consistencia por incidente\n")
df["sys_mod_count"] = pd.to_numeric(df["sys_mod_count"])
for c in ["reassignment_count", "reopen_count"]:
    df[c] = pd.to_numeric(df[c])
s = df.sort_values(["number", "sys_mod_count", "sys_updated_at"])
ult = s.groupby("number").tail(1).set_index("number")
p("Estado final por incidente: " + " · ".join(
    f"{k}={v:,}" for k, v in ult["incident_state"].value_counts(dropna=False).items()) + "\n")

const = ["opened_at", "priority", "category", "caller_id", "made_sla"]
for c in const:
    var = (s.groupby("number")[c].nunique(dropna=False) > 1).sum()
    p(f"- `{c}` cambia dentro del incidente en **{var:,}** incidentes ({pct(var, inc)})")
grp = (s.groupby("number")["assignment_group"].nunique() > 1).sum()
p(f"- Incidentes que pasan por más de un grupo: **{grp:,}** ({pct(grp, inc)})")

dec = (s.groupby("number")["sys_updated_at"].diff().dt.total_seconds() < 0).sum()
p(f"- Eventos con `sys_updated_at` anterior al evento previo (orden por sys_mod_count): **{dec:,}**")
dupmod = s.duplicated(["number", "sys_mod_count"]).sum()
p(f"- Eventos con `sys_mod_count` repetido dentro del incidente: **{dupmod:,}**")

r = ult
p(f"- Incidentes con `resolved_at` < `opened_at`: **{(r.resolved_at < r.opened_at).sum():,}**")
p(f"- Incidentes con `closed_at` < `resolved_at`: **{(r.closed_at < r.resolved_at).sum():,}**")
p(f"- Incidentes con `sys_created_at` nulo: **{r.sys_created_at.isna().sum():,}**")
p(f"- Incidentes cerrados sin `resolved_at`: **{(r.incident_state.eq('Closed') & r.resolved_at.isna()).sum():,}**")

ttr = (r.resolved_at - r.opened_at).dt.total_seconds() / 86400
p(f"\nDías hasta resolución (último evento): mediana {ttr.median():.2f}, p90 {ttr.quantile(.9):.2f}, máx {ttr.max():.1f}")
p(f"\nIncidentes que cumplen SLA (último evento): {pct(r.made_sla.eq('true').sum(), inc)}")
p(f"Con ≥1 reasignación: {pct((r.reassignment_count >= 1).sum(), inc)} · "
  f"con ≥1 reapertura: {pct((r.reopen_count >= 1).sum(), inc)}")

out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"OK → {out} ({len(L)} líneas)")
