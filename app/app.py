"""Dashboard Plotly Dash · Acceso a crédito de pequeños y medianos productores (ENA 2014–2025).

Lee los resultados agregados de app/datos/*.json (generados por src/10_exportar_dashboard.py).
No contiene registros individuales de productores.

Ejecutar:
    python app/app.py          →  http://127.0.0.1:8050
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import plotly.graph_objects as go
from dash import Dash, Input, Output, dash_table, dcc, html

DATOS = Path(__file__).resolve().parent / "datos"

# ───────────────────────────── paleta y estilo de gráficos ─────────────────────────────
VERDE, VERDE_OSC, MENTA, CORAL, ROSA, AMBAR = "#1f7a5a", "#17573f", "#a7d7b8", "#f26b3a", "#f4a7bb", "#f5b700"
TINTA, TINTA2, GRIS, GRID = "#0f1e17", "#5b6b66", "#c3ccc8", "#eef1f0"
FUENTE = "Plus Jakarta Sans, Inter, Segoe UI, Roboto, Arial, sans-serif"


def estilo(fig: go.Figure, alto: int = 360, **kw) -> go.Figure:
    fig.update_layout(
        height=alto, template="none", paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family=FUENTE, size=15, color=TINTA),
        margin=kw.pop("margin", dict(l=8, r=16, t=8, b=8)), showlegend=kw.pop("leyenda", False),
        hoverlabel=dict(bgcolor=TINTA, bordercolor=TINTA, font=dict(family=FUENTE, size=16, color="white"), align="left"),
        legend=kw.pop("legend", dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=14, color=TINTA2))),
        **kw,
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, showline=False, tickfont=dict(size=14, color=TINTA2),
                     title_font=dict(size=14, color=TINTA2), automargin=True)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, showline=False, tickfont=dict(size=14, color=TINTA2),
                     title_font=dict(size=14, color=TINTA2), automargin=True)
    return fig


CONFIG = {"displaylogo": False, "displayModeBar": False, "locale": "es"}


def grafico(fig: go.Figure, id_: str | None = None) -> dcc.Graph:
    kw = {"id": id_} if id_ else {}
    return dcc.Graph(figure=fig, config=CONFIG, **kw)


# ───────────────────────────── datos ─────────────────────────────
def cargar(nombre: str) -> dict[str, list[dict]]:
    return json.loads((DATOS / f"{nombre}.json").read_text(encoding="utf-8"))["tablas"]


P, D, M, S = cargar("procedimiento"), cargar("datos"), cargar("modelo"), cargar("shap")
fmt_int = lambda v: f"{v:,.0f}"

EMB = {r["clave"]: r["registros"] for r in P["embudo"]}
MET = {r["clave"]: r for r in M["metricas"]}
INFO = {r["clave"]: r["valor"] for r in M["modelo_info"]}
INFO["n_variables"] = int(INFO["n_variables"])
REGISTROS = EMB["hist"] + EMB["ena2025"]
FACTOR = S["shap_importancia"][0]["etiqueta"]
EFECTO = {r["factor"]: r["efecto_pp"] for r in S["shap_efectos"]}
CURVA = {r["k"]: r for r in M["seleccion_curva"]}
CONF = {r["clave"]: r for r in M["confusion"]}
AUC, AUCPR, AZARPR = MET["auc_roc"]["v2"], MET["auc_pr"]["v2"], MET["auc_pr"]["trivial_v2"]


# ───────────────────────────── componentes ─────────────────────────────
def numero(valor) -> list:
    """Cifra grande: primer grupo en tinta y el resto atenuado (p. ej. 49,837)."""
    if isinstance(valor, float) and not valor.is_integer():
        return [f"{valor:.3f}"]
    s = fmt_int(valor)
    i = s.find(",")
    return [s] if i < 0 else [s[:i], html.Span(s[i:])]


def kpi(titulo: str, valor, pill: str, color: str, sube: bool = False, ancho: str = "s3") -> html.Div:
    return html.Div([
        html.P([html.I(style={"background": color}), titulo], className="t"),
        html.P(numero(valor), className="v"),
        html.Span(pill, className="pill up" if sube else "pill"),
    ], className=f"tarjeta kpi {ancho}")


def tarjeta(titulo: str, nota: str | None, *hijos, ancho: str = "s12") -> html.Div:
    cab = html.Div([html.H2(titulo)] + ([html.P(nota, className="nota")] if nota else []))
    return html.Div([html.Div([cab], className="cab")] + list(hijos), className=f"tarjeta {ancho}")


def encabezado(titulo: str, *bajada) -> html.Div:
    return html.Div([html.Div([html.H1(titulo), html.P(list(bajada), className="bajada")])], className="encabezado")


def tabla(filas, columnas, id_, ancho_texto=False, alto=None):
    """columnas: (campo, título, formato) con formato None | 'int' | '3'."""
    def fmt(v, f):
        if v is None:
            return "—"
        if f == "int":
            return fmt_int(v)
        if f == "3":
            return f"{v:.3f}"
        return v
    datos = [{c: fmt(r.get(c), f) for c, _, f in columnas} for r in filas]
    estilo_tabla = {"overflowX": "auto"}
    if alto:
        estilo_tabla.update({"maxHeight": alto, "overflowY": "auto"})
    return dash_table.DataTable(
        id=id_, data=datos, columns=[{"name": t, "id": c} for c, t, _ in columnas],
        style_as_list_view=True, page_action="none",
        style_table=estilo_tabla,
        style_header={"fontWeight": "700", "fontSize": "13px", "backgroundColor": "#f6f8f9", "color": TINTA2,
                      "border": "none", "borderBottom": f"1px solid {GRID}", "padding": "11px 14px", "fontFamily": FUENTE,
                      "whiteSpace": "normal", "textTransform": "uppercase", "letterSpacing": ".05em"},
        style_cell={"fontSize": "15px", "fontFamily": FUENTE, "color": TINTA, "padding": "11px 14px", "textAlign": "left",
                    "border": "none", "borderBottom": f"1px solid {GRID}", "whiteSpace": "normal" if ancho_texto else "nowrap",
                    "height": "auto", "backgroundColor": "white"},
        style_cell_conditional=[{"if": {"column_id": c}, "textAlign": "right"} for c, _, f in columnas if f],
    )


# ───────────────────────────── figuras ─────────────────────────────
def fig_barras_h(etiquetas, valores, texto, colores, hover, alto=None, x_titulo=None, log=False, ref=None):
    n = len(etiquetas)
    fig = go.Figure(go.Bar(
        y=etiquetas, x=valores, orientation="h", marker=dict(color=colores, line=dict(width=0), cornerradius=6),
        text=texto, textposition="outside", textfont=dict(size=15, color=TINTA), cliponaxis=False,
        hovertext=hover, hoverinfo="text",
    ))
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(size=15, color=TINTA))
    lo, hi = min(min(valores), 0), max(max(valores), 0)
    if log:
        rango = [math.log10(min(valores)) - 0.3, math.log10(max(valores)) + 0.45]
    else:
        span = (hi - lo) or 1
        rango = [lo - (0.5 * span if lo < 0 else 0), hi + 0.3 * span]
    fig.update_xaxes(title_text=x_titulo, type="log" if log else "linear", range=rango, zeroline=True, zerolinecolor=GRIS)
    if log:
        fig.update_xaxes(dtick=1, tickformat="~s")
    if ref is not None:
        fig.add_vline(x=ref, line=dict(color=GRIS, dash="dot", width=2))
    return estilo(fig, alto or max(240, 42 * n + 56), bargap=0.38)


def fig_efectos(filas):
    filas = sorted(filas, key=lambda r: -r["efecto_pp"])
    return fig_barras_h(
        [r["factor"] for r in filas], [r["efecto_pp"] for r in filas], [f"{r['efecto_pp']:+.1f}" for r in filas],
        [VERDE if r["efecto_pp"] >= 0 else CORAL for r in filas],
        [f"<b>{r['factor']}</b><br>{r['efecto_pp']:+.1f} puntos porcentuales" for r in filas],
        x_titulo="Puntos porcentuales",
    )


def fig_anio(alto=330):
    filas = D["credito_anio"]
    x = [str(r["ANIO"]) for r in filas]
    y = [r["tasa_credito"] for r in filas]
    corte = x.index("2023") - 0.5
    fig = go.Figure(go.Scatter(
        x=x, y=y, mode="lines+markers+text", line=dict(color=VERDE, width=3), fill="tozeroy", fillcolor="rgba(31,122,90,0.10)",
        marker=dict(size=11, color="white", line=dict(color=VERDE, width=3)),
        text=[f"{v:.1f} %" for v in y], textposition="top center", textfont=dict(size=15, color=TINTA),
        hovertext=[f"<b>{r['ANIO']}</b><br>{r['tasa_credito']:.1f} % con crédito<br>{fmt_int(r['n_muestra'])} productores encuestados"
                   for r in filas], hoverinfo="text",
    ))
    fig.add_vline(x=corte, line=dict(color=GRIS, dash="dot", width=2))
    fig.add_annotation(x=corte, y=max(y) * 1.25, text="Nuevo diseño muestral", showarrow=False, xanchor="left",
                       font=dict(size=13, color=TINTA2), xshift=6)
    fig.update_xaxes(type="category", showgrid=False, tickangle=0, range=[-0.6, len(x) - 0.4])
    fig.update_yaxes(range=[0, max(y) * 1.32], ticksuffix=" %")
    return estilo(fig, alto)


def fig_gauge():
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=AUC, number=dict(valueformat=".3f", font=dict(size=46, color=TINTA, family=FUENTE)),
        gauge=dict(axis=dict(range=[0.5, 1], tickvals=[0.5, 0.6, 0.7, 0.8, 0.9, 1], tickfont=dict(size=13, color=TINTA2)),
                   bar=dict(color=VERDE, thickness=0.32), bgcolor=GRID, borderwidth=0),
    ))
    return estilo(fig, 250, margin=dict(l=28, r=28, t=20, b=8))


def fig_donut():
    con = CONF["10"]["n"] + CONF["11"]["n"]
    sin = CONF["00"]["n"] + CONF["01"]["n"]
    fig = go.Figure(go.Pie(
        labels=["Con crédito", "Sin crédito"], values=[con, sin], hole=0.68, sort=False, direction="clockwise",
        marker=dict(colors=[CORAL, MENTA], line=dict(color="white", width=3)), textinfo="none",
        hovertemplate="<b>%{label}</b><br>%{value:,} productores<br>%{percent}<extra></extra>",
    ))
    fig.add_annotation(text=f"<b>{100 * con / (con + sin):.1f} %</b><br><span style='font-size:13px;color:{TINTA2}'>con crédito</span>",
                       showarrow=False, font=dict(size=26, color=TINTA, family=FUENTE))
    return estilo(fig, 250, leyenda=True, legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center", font=dict(size=14, color=TINTA2)))


EMBUDO = [
    ("Registros originales ENA 2014–2025", REGISTROS),
    ("Una fila por productor y año", EMB["productor_anio"]),
    ("Población de estudio", EMB["modelado"]),
    ("Después de la limpieza", EMB["limpio"]),
    ("Muestra del modelo", EMB["muestra"]),
    ("Datos de prueba", EMB["prueba"]),
]


def fig_embudo():
    return fig_barras_h(
        [e for e, _ in EMBUDO], [v for _, v in EMBUDO], [fmt_int(v) for _, v in EMBUDO],
        [CORAL if e == "Muestra del modelo" else VERDE for e, _ in EMBUDO],
        [f"<b>{e}</b><br>{fmt_int(v)} registros" for e, v in EMBUDO],
        x_titulo="Registros (escala logarítmica)", log=True,
    )


def fig_grupo(variable):
    filas = [r for r in D["credito_grupo"] if r["variable"] == variable]
    prom = sum(r["tasa_credito"] * r["pct_poblacion"] for r in filas) / sum(r["pct_poblacion"] for r in filas)
    maximo = max(r["tasa_credito"] for r in filas)
    return fig_barras_h(
        [r["categoria"] for r in filas], [r["tasa_credito"] for r in filas], [f"{r['tasa_credito']:.1f} %" for r in filas],
        [VERDE if r["tasa_credito"] == maximo else MENTA for r in filas],
        [f"<b>{r['categoria']}</b><br>{r['tasa_credito']:.1f} % con crédito<br>{r['pct_poblacion']:.1f} % de los productores" for r in filas],
        x_titulo="% con crédito · línea punteada = promedio", ref=prom,
    )


def fig_depto():
    filas = sorted(D["credito_depto"], key=lambda r: -r["tasa_credito"])
    return fig_barras_h(
        [r["departamento"] for r in filas], [r["tasa_credito"] for r in filas], [f"{r['tasa_credito']:.1f} %" for r in filas],
        [CORAL if r["departamento"] == "Puno" else VERDE for r in filas],
        [f"<b>{r['departamento']}</b><br>{r['tasa_credito']:.1f} % con crédito" for r in filas],
        alto=720, x_titulo="% con crédito · Puno en coral",
    )


def fig_curva(tabla_, xk, yk, x_t, y_t, ref):
    pts = M[tabla_]
    u = INFO["umbral"]
    m = min(pts, key=lambda r: abs(r["umbral"] - u))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ref[0], y=ref[1], mode="lines", line=dict(color=GRIS, dash="dot", width=2), hoverinfo="skip", name="Azar"))
    fig.add_trace(go.Scatter(x=[r[xk] for r in pts], y=[r[yk] for r in pts], mode="lines", line=dict(color=VERDE, width=3), name="XGBoost",
                             hovertext=[f"<b>Umbral {r['umbral']:.3f}</b><br>{x_t}: {r[xk]:.3f}<br>{y_t}: {r[yk]:.3f}" for r in pts], hoverinfo="text"))
    fig.add_trace(go.Scatter(x=[m[xk]], y=[m[yk]], mode="markers+text", marker=dict(size=14, color=CORAL, line=dict(color="white", width=2)),
                             text=[f"  umbral {u:.3f}"], textposition="middle right", textfont=dict(size=14), name="Umbral elegido",
                             hovertext=[f"<b>Umbral elegido {u:.3f}</b>"], hoverinfo="text"))
    fig.update_xaxes(range=[0, 1], title_text=x_t)
    fig.update_yaxes(range=[0, 1.02], title_text=y_t)
    return estilo(fig, 340, leyenda=True)


def fig_calibracion():
    c = M["calibracion"]
    top = max(max(r["prob_media"], r["observado"]) for r in c) * 1.1
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[0, top], y=[0, top], mode="lines", line=dict(color=GRIS, dash="dot", width=2), name="Calibración perfecta", hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=[r["prob_media"] for r in c], y=[r["observado"] for r in c], mode="lines+markers", name="XGBoost",
                             line=dict(color=VERDE, width=3), marker=dict(size=10, color="white", line=dict(color=VERDE, width=3)),
                             hovertext=[f"<b>Decil {r['decil']}</b><br>Predicha: {r['prob_media']:.1f} %<br>Real: {r['observado']:.1f} %" for r in c],
                             hoverinfo="text"))
    fig.update_xaxes(range=[0, top], ticksuffix=" %", title_text="Probabilidad predicha")
    fig.update_yaxes(range=[0, top], ticksuffix=" %", title_text="Con crédito (real)")
    return estilo(fig, 340, leyenda=True)


def matriz_confusion():
    def celda(k, tipo):
        r = CONF[k]
        return html.Div([html.Span(fmt_int(r["n"]), className="n"), html.Span(f"{r['pct_fila']:.1f} % de la fila", className="p")], className=f"celda {tipo}")
    return html.Div([
        html.Div("", className="ce"), html.Div("Predice sin crédito", className="ce"), html.Div("Predice con crédito", className="ce"),
        html.Div("Real sin crédito", className="ce"), celda("00", "acierto"), celda("01", "error"),
        html.Div("Real con crédito", className="ce"), celda("10", "error"), celda("11", "acierto"),
    ], className="matriz")


METRICAS_GRUPO = {"auc_roc": "AUC-ROC", "auc_pr": "AUC-PR", "bal_acc": "Balanced accuracy", "f1": "F1 (con crédito)", "mcc": "MCC"}


def fig_por_grupo(metrica):
    filas = M["metricas_grupo"]
    etiquetas = [str(r["valor"]) for r in filas]
    fig = go.Figure(go.Bar(
        x=etiquetas, y=[r[metrica] for r in filas], marker=dict(color=[VERDE if r["grupo"] == "ANIO" else CORAL for r in filas], cornerradius=8),
        text=[f"{r[metrica]:.3f}" for r in filas], textposition="outside", textfont=dict(size=15), cliponaxis=False,
        hovertext=[f"<b>{e}</b><br>{METRICAS_GRUPO[metrica]}: {r[metrica]:.3f}<br>{fmt_int(r['n'])} productores · {r['prevalencia']:.1f} % con crédito"
                   for e, r in zip(etiquetas, filas)], hoverinfo="text",
    ))
    fig.update_yaxes(title_text=METRICAS_GRUPO[metrica], range=[0, max(r[metrica] for r in filas) * 1.2])
    fig.update_xaxes(showgrid=False, type="category")
    return estilo(fig, 330, bargap=0.4)


def fig_seleccion():
    filas = [r for r in M["seleccion_curva"] if r["k"] != 35]
    todas, k18 = CURVA[35], CURVA[18]
    fig = go.Figure()
    fig.add_hline(y=todas["auc_pr_cv"], line=dict(color=GRIS, dash="dot", width=2),
                  annotation_text=f"35 variables: {todas['auc_pr_cv']:.3f}", annotation_position="bottom right", annotation_font_size=13)
    fig.add_trace(go.Scatter(
        x=[r["k"] for r in filas], y=[r["auc_pr_cv"] for r in filas], mode="lines+markers", line=dict(color=VERDE, width=3),
        marker=dict(size=9, color="white", line=dict(color=VERDE, width=3)),
        error_y=dict(type="data", array=[r["auc_pr_sd"] for r in filas], color=GRIS, thickness=1.5, width=4),
        hovertext=[f"<b>{r['k']} variables</b><br>AUC-PR {r['auc_pr_cv']:.3f} ± {r['auc_pr_sd']:.3f}" for r in filas], hoverinfo="text"))
    fig.add_trace(go.Scatter(x=[18], y=[k18["auc_pr_cv"]], mode="markers+text", marker=dict(size=16, color=CORAL, line=dict(color="white", width=2)),
                             text=["18 elegidas"], textposition="top center", textfont=dict(size=14), hoverinfo="skip"))
    fig.update_xaxes(title_text="Número de variables", tickvals=[r["k"] for r in filas], showgrid=False)
    fig.update_yaxes(title_text="AUC-PR (validación cruzada)")
    return estilo(fig, 340)


def fig_importancia():
    filas = S["shap_importancia"]
    return fig_barras_h(
        [r["etiqueta"] for r in filas], [r["shap"] for r in filas], [f"{r['shap']:.3f}" for r in filas],
        [VERDE if i < 5 else MENTA for i in range(len(filas))],
        [f"<b>{r['etiqueta']}</b><br>Importancia: {r['shap']:.3f}" for r in filas], x_titulo="Importancia media |SHAP| · las 5 principales en verde",
    )


DEPENDENCIA = list(dict.fromkeys(r["etiqueta"] for r in S["shap_dependencia"]))


def fig_dependencia(etiqueta):
    filas = [r for r in S["shap_dependencia"] if r["etiqueta"] == etiqueta]
    es_sup = filas[0]["variable"] == "SUP_COSECHADA_HA"
    x = [max(r["x"], 0.005) if es_sup else r["x"] for r in filas]
    y = [r["shap"] for r in filas]
    fig = go.Figure(go.Scatter(
        x=x, y=y, mode="lines+markers", line=dict(color=VERDE, width=3),
        marker=dict(size=11, color=[VERDE if v >= 0 else CORAL for v in y], line=dict(color="white", width=2)),
        hovertext=[f"<b>{etiqueta}: {r['x']:g}</b><br>Aporte medio: {r['shap']:+.2f}<br>{fmt_int(r['n'])} productores" for r in filas], hoverinfo="text"))
    fig.add_hline(y=0, line=dict(color=GRIS, width=2))
    fig.update_xaxes(title_text=etiqueta + (" · escala logarítmica" if es_sup else ""), type="log" if es_sup else "linear")
    fig.update_yaxes(title_text="Aporte a la predicción (SHAP)")
    return estilo(fig, 340)


def fig_shap_depto():
    filas = sorted(S["shap_depto"], key=lambda r: -r["shap"])
    return fig_barras_h(
        [r["departamento"] for r in filas], [r["shap"] for r in filas], [f"{r['shap']:+.2f}" for r in filas],
        [VERDE if r["shap"] >= 0 else CORAL for r in filas],
        [f"<b>{r['departamento']}: {r['shap']:+.2f}</b><br>{'Favorece' if r['shap'] >= 0 else 'Dificulta'} el acceso a crédito" for r in filas],
        alto=720, x_titulo="Efecto del departamento (+ favorece, − dificulta)",
    )


# ───────────────────────────── contenido del procedimiento ─────────────────────────────
PASOS = [
    ("Recolección", "Microdatos de la Encuesta Nacional Agropecuaria del INEI: 2014–2024 y 2025.", f"{fmt_int(REGISTROS)} registros"),
    ("Organización", "Conversión a formato columnar y carga en una base de datos SQL para consultas rápidas.", "11 años de encuesta"),
    ("Integración", "Una fila por productor y año; cultivos, hogar y animales resumidos por productor.", f"{fmt_int(EMB['productor_anio'])} productor-año"),
    ("Población de estudio", "Pequeños y medianos productores en los años con datos de crédito y superficie.", f"{fmt_int(EMB['modelado'])} productores"),
    ("Limpieza", "8 reglas de consistencia; el resultado no tiene valores faltantes.", f"{fmt_int(EMB['limpio'])} productores"),
    ("Muestra", "Estratificada por año y región, con conglomerados completos.", f"{fmt_int(EMB['muestra'])} productores"),
    ("Selección de variables", "De 35 candidatas a las más importantes según SHAP, sin redundancias.", f"{INFO['n_variables']} variables"),
    ("Modelo", "XGBoost con validación cruzada agrupada y 20 % de datos de prueba.", f"AUC-ROC {AUC:.3f}"),
    ("Interpretación", "SHAP: qué factores pesan y cuánto cambian la probabilidad de crédito.", FACTOR.split(" (")[0]),
]

DECISIONES = [
    ("Años 2016, 2017, 2019 y 2022–2025", "Son los años con capítulo de crédito y superficie en hectáreas; 2021 no incluyó el capítulo de crédito."),
    ("Pequeños y medianos productores", "Los grandes productores no están en todos los años y forman otra población."),
    ("Objetivo: solicitó y obtuvo crédito", "Mide el acceso efectivo al crédito en los últimos 12 meses."),
    ("Sin imputar datos", "Se trabajó solo con registros completos después de la limpieza."),
    ("Muestra estratificada", "Mantiene las proporciones por año y región y agiliza el entrenamiento."),
    (f"{INFO['n_variables']} variables", f"Mismo desempeño que con las 35 (AUC-PR {CURVA[18]['auc_pr_cv']:.3f} frente a {CURVA[35]['auc_pr_cv']:.3f})."),
    ("Validación agrupada por conglomerado", "Evita que productores vecinos estén a la vez en entrenamiento y prueba."),
    ("Umbral por máximo F1", "Equilibra precisión y recall con clases desbalanceadas."),
]


def resultado_variable(r):
    if r["seleccionada"]:
        return "En el modelo"
    return "Redundante" if r["motivo"].startswith("redundante") else "Baja importancia"


# ───────────────────────────── páginas ─────────────────────────────
def pagina_resumen():
    efectos_top = sorted(S["shap_efectos"], key=lambda r: -abs(r["efecto_pp"]))[:7]
    return [
        encabezado("Resumen", "Con ", html.B(fmt_int(EMB["muestra"])), " productores y ", html.B(str(INFO["n_variables"])),
                   " variables, XGBoost distingue a quienes obtienen crédito con un AUC-ROC de ", html.B(f"{AUC:.3f}"),
                   ". El factor que más pesa es la ", html.B(FACTOR.lower()), "."),
        html.Div([
            kpi("Registros procesados", REGISTROS, "ENA 2014–2025", VERDE),
            kpi("Productores en el modelo", EMB["muestra"], "Muestra estratificada", CORAL),
            kpi("AUC-ROC", AUC, f"+{AUC - 0.5:.3f} sobre el azar", AMBAR, sube=True),
            kpi("AUC-PR", AUCPR, f"{AUCPR / AZARPR:.1f} veces el azar", ROSA, sube=True),
            tarjeta("Lo que más cambia la probabilidad de crédito", "Cambio promedio en puntos porcentuales.", grafico(fig_efectos(efectos_top)), ancho="s8"),
            tarjeta("Capacidad de distinguir", "AUC-ROC en datos no vistos · 0.5 es azar, 1 es perfecto.", grafico(fig_gauge()), ancho="s4"),
            tarjeta("Acceso a crédito por año", "% de productores que solicitaron y obtuvieron crédito.", grafico(fig_anio()), ancho="s8"),
            tarjeta("Productores con crédito", f"En los {fmt_int(EMB['prueba'])} productores de prueba.", grafico(fig_donut()), ancho="s4"),
        ], className="bento"),
    ]


def pagina_procedimiento():
    pasos = [html.Div([
        html.Div([html.Div(str(i), className="num"), html.H3(t)], className="cabeza"),
        html.P(d), html.Span(c, className="cifra"),
    ], className="paso" + (" final" if t == "Muestra" else "")) for i, (t, d, c) in enumerate(PASOS, 1)]
    reglas = [r for r in P["limpieza"] if r["codigo"].startswith("L")]
    return [
        encabezado("Procedimiento", "De ", html.B(f"{REGISTROS / 1e6:.1f} millones"), " de registros a ", html.B(fmt_int(EMB["muestra"])),
                   " productores en ", html.B(f"{len(PASOS)} pasos"), ": organizar, integrar, limpiar, muestrear, modelar e interpretar."),
        html.Div([
            tarjeta("Cómo se hizo", None, html.Div(pasos, className="pasos")),
            tarjeta("Registros en cada etapa", "Escala logarítmica. En coral, la muestra del modelo.", grafico(fig_embudo()), ancho="s7"),
            tarjeta("Reglas de limpieza", "Aplicadas en orden.",
                    tabla(reglas, [("regla", "Regla", None), ("eliminados", "Quitados", "int"), ("quedan", "Quedan", "int")], "t-limpieza", True),
                    ancho="s5"),
            tarjeta("Decisiones principales", None,
                    html.Div([html.Div([html.Div(className="marca-d"), html.Div([html.H3(t), html.P(m)])], className="decision") for t, m in DECISIONES],
                             className="decisiones")),
        ], className="bento"),
    ]


def pagina_datos():
    reg = [r for r in D["credito_grupo"] if r["variable"] == "Región natural"]
    alto, bajo = max(reg, key=lambda r: r["tasa_credito"]), min(reg, key=lambda r: r["tasa_credito"])
    variables = list(dict.fromkeys(r["variable"] for r in D["credito_grupo"]))
    return [
        encabezado("Datos", "El acceso a crédito es muy desigual: ", html.B(f"{alto['categoria']} {alto['tasa_credito']:.1f} %"), " frente a ",
                   html.B(f"{bajo['categoria']} {bajo['tasa_credito']:.1f} %"), ". Porcentajes ponderados con el factor de expansión del INEI."),
        html.Div([
            tarjeta("Acceso a crédito por año", "La línea punteada marca el nuevo diseño muestral del INEI (2023).", grafico(fig_anio(360)), ancho="s6"),
            tarjeta("Acceso a crédito por grupo", "Elige un grupo. La línea punteada es el promedio.",
                    dcc.Dropdown(variables, variables[0], id="sel-grupo", clearable=False, className="control"),
                    grafico(fig_grupo(variables[0]), "g-grupo"), ancho="s6"),
            tarjeta("Acceso a crédito por departamento", None, grafico(fig_depto())),
        ], className="bento"),
    ]


def pagina_modelo():
    met = [{"metrica": r["metrica"], "modelo": r["v2"], "azar": r["trivial_v2"]} for r in M["metricas"]]
    variables = [{"puesto": r["puesto_shap"], "descripcion": r["descripcion"], "shap": r["shap_medio_abs"], "resultado": resultado_variable(r)}
                 for r in M["variables"]]
    return [
        encabezado("Modelo", "En datos no vistos, XGBoost logra AUC-ROC ", html.B(f"{AUC:.3f}"), " y AUC-PR ", html.B(f"{AUCPR:.3f}"),
                   f" ({AUCPR / AZARPR:.1f} veces el azar), con probabilidades calibradas y desempeño estable entre años."),
        html.Div([
            tarjeta("Capacidad de distinguir", "AUC-ROC · 0.5 es azar, 1 es perfecto.", grafico(fig_gauge()), ancho="s4"),
            tarjeta("Métricas en datos de prueba", f"{fmt_int(EMB['prueba'])} productores de conglomerados no vistos.",
                    tabla(met, [("metrica", "Métrica", None), ("modelo", "XGBoost", "3"), ("azar", "Al azar", "3")], "t-metricas"), ancho="s8"),
            tarjeta("Curva ROC", None, grafico(fig_curva("curva_roc", "fpr", "tpr", "Falsos positivos", "Sensibilidad", ([0, 1], [0, 1]))), ancho="s6"),
            tarjeta("Curva precisión–recall", None, grafico(fig_curva("curva_pr", "recall", "precision", "Recall", "Precisión", ([0, 1], [AZARPR] * 2))), ancho="s6"),
            tarjeta("Calibración", "Si los puntos siguen la diagonal, las probabilidades son confiables.", grafico(fig_calibracion()), ancho="s7"),
            tarjeta("Matriz de confusión", f"Umbral de decisión {INFO['umbral']:.3f}.", matriz_confusion(), ancho="s5"),
            tarjeta("Desempeño por año y región", "Elige la métrica. Verde: años · coral: regiones.",
                    dcc.Dropdown([{"label": v, "value": k} for k, v in METRICAS_GRUPO.items()], "auc_roc", id="sel-metrica", clearable=False, className="control"),
                    grafico(fig_por_grupo("auc_roc"), "g-por-grupo")),
            tarjeta("¿Cuántas variables hacen falta?", "AUC-PR (± 1 desviación estándar) según el número de variables.", grafico(fig_seleccion()), ancho="s5"),
            tarjeta("Variables candidatas", None,
                    tabla(variables, [("puesto", "#", "int"), ("descripcion", "Variable", None), ("shap", "Importancia", "3"),
                                      ("resultado", "Resultado", None)], "t-variables", True, alto="340px"), ancho="s7"),
        ], className="bento"),
    ]


def pagina_interpretacion():
    sup = next(v for k, v in EFECTO.items() if k.startswith("Superficie cosechada"))
    return [
        encabezado("Interpretación", "La ", html.B("escala de producción"), " es lo que más pesa: pasar de 0.29 a 2.5 ha cosechadas suma ",
                   html.B(f"{sup:+.1f} puntos"), f". Le siguen la asociatividad ({EFECTO['Asociado']:+.1f}), la capacitación "
                   f"({EFECTO['Recibió capacitación']:+.1f}) y el uso de fertilizantes ({EFECTO['Usa fertilizantes']:+.1f}). "
                   "Son asociaciones del modelo, no causas."),
        html.Div([
            tarjeta("Importancia de cada variable", "Aporte medio a la predicción (SHAP).", grafico(fig_importancia()), ancho="s6"),
            tarjeta("Efecto en puntos porcentuales", "De No a Sí, o del percentil 25 al 75.", grafico(fig_efectos(S["shap_efectos"])), ancho="s6"),
            tarjeta("Forma del efecto", "Elige una variable. Sobre la línea gris aumenta la probabilidad de crédito; debajo la reduce.",
                    dcc.Dropdown(DEPENDENCIA, DEPENDENCIA[0], id="sel-dependencia", clearable=False, className="control"),
                    grafico(fig_dependencia(DEPENDENCIA[0]), "g-dependencia")),
            tarjeta("Efecto del departamento", "A igualdad de características. Puno tiene efecto positivo: su bajo acceso se explica por "
                    "las características de sus productores, no por la ubicación.", grafico(fig_shap_depto()), ancho="s7"),
            tarjeta("Importancia por región", None,
                    tabla(S["shap_region"], [("etiqueta", "Variable", None), ("Costa", "Costa", "3"), ("Sierra", "Sierra", "3"), ("Selva", "Selva", "3")],
                          "t-region", True), ancho="s5"),
        ], className="bento"),
    ]


PAGINAS = {"resumen": ("Resumen", pagina_resumen), "procedimiento": ("Procedimiento", pagina_procedimiento),
           "datos": ("Datos", pagina_datos), "modelo": ("Modelo", pagina_modelo), "interpretacion": ("Interpretación", pagina_interpretacion)}

# ───────────────────────────── aplicación ─────────────────────────────
app = Dash(__name__, title="Crédito agropecuario · ENA", suppress_callback_exceptions=True, external_stylesheets=[
    "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap"])

app.layout = html.Div([
    html.Aside([
        html.Div([html.Div([html.I(), html.I(), html.I(), html.I()], className="logo"),
                  html.Div(["Crédito ENA", html.Small("Perú · INEI")], className="nombre")], className="marca"),
        html.Div("Secciones", className="rotulo"),
        dcc.RadioItems(id="nav", options=[{"label": t, "value": k} for k, (t, _) in PAGINAS.items()], value="resumen",
                       className="nav", labelClassName="nav-item"),
        html.Div([html.B(f"AUC-ROC {AUC:.3f}"), f"{fmt_int(EMB['muestra'])} productores · {INFO['n_variables']} variables"], className="ficha"),
    ], className="lateral"),
    html.Main(id="pagina", className="principal"),
], className="app")


@app.callback(Output("pagina", "children"), Input("nav", "value"))
def _pagina(v):
    return PAGINAS.get(v, PAGINAS["resumen"])[1]()


@app.callback(Output("g-grupo", "figure"), Input("sel-grupo", "value"))
def _grupo(v):
    return fig_grupo(v)


@app.callback(Output("g-por-grupo", "figure"), Input("sel-metrica", "value"))
def _metrica(v):
    return fig_por_grupo(v)


@app.callback(Output("g-dependencia", "figure"), Input("sel-dependencia", "value"))
def _dependencia(v):
    return fig_dependencia(v)


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
