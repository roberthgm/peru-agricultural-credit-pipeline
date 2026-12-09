"""Fase 5 · Análisis exploratorio del dataset de acceso a crédito.

Entrada: data/processed/modelo_credito.parquet
Salida:  reports/eda/  (figuras PNG + tablas CSV + resumen_eda.md)

Todas las tasas de acceso a crédito son PONDERADAS con FACTOR_EXP (representan a la población
de pequeños y medianos productores), salvo que se indique "muestra".
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data" / "processed" / "modelo_credito.parquet"
DICC = RAIZ / "docs" / "variables_modelo_credito.csv"
SAL = RAIZ / "reports" / "eda"

# Paleta (guía dataviz, modo claro): una serie = azul; textos en tinta neutra
AZUL, NARANJA = "#2a78d6", "#eb6834"
TXT, TXT2, GRID, FONDO = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10,
})

NOMBRES = {
    "REGION": {1: "Costa", 2: "Sierra", 3: "Selva"},
    "SEXO_MUJER": {0: "Hombre", 1: "Mujer"},
    "LENGUA_NATIVA": {0: "Castellano / otra", 1: "Lengua nativa"},
}


def tasa(g: pd.DataFrame) -> float:
    return float(np.average(g.ACCESO_CREDITO, weights=g.FACTOR_EXP))


def categorizar(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    d["EDAD_GRUPO"] = pd.cut(d.EDAD, [0, 35, 50, 65, 120], right=False,
                             labels=["<35", "35–49", "50–64", "65+"])
    d["EDUCACION_GRUPO"] = pd.cut(d.EDUCACION, [0, 2, 4, 6, 10],
                                  labels=["Sin nivel / inicial", "Primaria", "Secundaria", "Superior"])
    d["SUPERFICIE_GRUPO"] = pd.cut(d.SUP_TOTAL_HA, [-0.01, 1, 3, 10, 50, np.inf],
                                   labels=["<1 ha", "1–3 ha", "3–10 ha", "10–50 ha", "≥50 ha"])
    for v, m in NOMBRES.items():
        d[v + "_TXT"] = d[v].map(m)
    return d


def tasas_por_grupo(d: pd.DataFrame, grupos: dict[str, str]) -> pd.DataFrame:
    filas = []
    for col, titulo in grupos.items():
        for cat, g in d.dropna(subset=[col]).groupby(col, observed=True):
            if len(g) < 100:
                continue
            etiqueta = {0: "No", 1: "Sí"}.get(cat, cat) if d[col].dropna().isin([0, 1]).all() else cat
            filas.append({"variable": titulo, "categoria": str(etiqueta), "n_muestra": len(g),
                          "pct_poblacion": 100 * g.FACTOR_EXP.sum() / d.loc[d[col].notna(), "FACTOR_EXP"].sum(),
                          "tasa_credito": 100 * tasa(g)})
    return pd.DataFrame(filas)


def fig_por_anio(d: pd.DataFrame) -> pd.DataFrame:
    t = d.groupby("ANIO").apply(lambda g: pd.Series({
        "n_muestra": len(g), "con_credito_muestra": int(g.ACCESO_CREDITO.sum()),
        "tasa_credito": 100 * tasa(g), "productores_expandidos": g.FACTOR_EXP.sum()}), include_groups=False)
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    x = [str(a) for a in t.index]
    ax.plot(x, t.tasa_credito, color=AZUL, lw=2, marker="o", ms=8, mec=FONDO, mew=2)
    for xi, yi in zip(x, t.tasa_credito):
        ax.annotate(f"{yi:.1f} %", (xi, yi), textcoords="offset points", xytext=(0, 9), ha="center", color=TXT, fontsize=9)
    ax.set_ylim(0, max(t.tasa_credito) * 1.3)
    ax.axvline(3.5, color=TXT2, lw=1, ls=":")
    ax.text(3.6, ax.get_ylim()[1] * 0.95, "nuevo diseño muestral →", color=TXT2, fontsize=8, va="top")
    ax.set_ylabel("% con acceso a crédito")
    ax.set_title("Acceso a crédito por año (ponderado)", loc="left", color=TXT, fontsize=12)
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(SAL / "01_credito_por_anio.png", dpi=150)
    plt.close(fig)
    return t


def fig_por_grupo(t: pd.DataFrame, total: float, nombre: str, titulo: str) -> None:
    variables = t.variable.unique()
    alto = [len(t[t.variable == v]) for v in variables]
    fig, axes = plt.subplots(len(variables), 1, figsize=(7.5, 0.42 * sum(alto) + 0.55 * len(variables) + 0.6),
                             gridspec_kw={"height_ratios": alto}, sharex=True)
    axes = np.atleast_1d(axes)
    xmax = t.tasa_credito.max() * 1.22
    for ax, v in zip(axes, variables):
        s = t[t.variable == v]
        y = np.arange(len(s))[::-1]
        ax.barh(y, s.tasa_credito, height=0.55, color=AZUL)
        for yi, val, n in zip(y, s.tasa_credito, s.n_muestra):
            ax.text(val + xmax * 0.01, yi, f"{val:.1f} %", va="center", fontsize=8.5, color=TXT)
        ax.set_yticks(y, s.categoria, fontsize=9)
        ax.axvline(total, color=TXT2, lw=1, ls=":")
        ax.set_title(v, loc="left", fontsize=10, color=TXT, pad=4)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, xmax)
    axes[-1].set_xlabel(f"% con acceso a crédito (ponderado) · línea punteada = promedio {total:.1f} %")
    fig.suptitle(titulo, x=0.01, ha="left", fontsize=12, color=TXT)
    fig.tight_layout()
    fig.savefig(SAL / nombre, dpi=150)
    plt.close(fig)


def poder_univariado(d: pd.DataFrame, predictores: list[str], categoricas: list[str]) -> pd.DataFrame:
    """AUC de cada predictor por sí solo (0.5 = no discrimina). Dirección: + si más valor → más crédito.
    Categóricas (región, departamento): se usa la tasa de crédito de su categoría (dirección = 'cat.')."""
    filas = []
    for v in predictores:
        s = d[[v, "ACCESO_CREDITO"]].dropna()
        if v in categoricas:
            x = s.groupby(v).ACCESO_CREDITO.transform("mean")
            auc = roc_auc_score(s.ACCESO_CREDITO, x)
            filas.append({"variable": v, "auc_univariado": round(auc, 3), "direccion": "cat.",
                          "pct_faltante": round(100 * d[v].isna().mean(), 1)})
            continue
        auc = roc_auc_score(s.ACCESO_CREDITO, s[v])
        filas.append({"variable": v, "auc_univariado": round(max(auc, 1 - auc), 3),
                      "direccion": "+" if auc >= 0.5 else "−", "pct_faltante": round(100 * d[v].isna().mean(), 1)})
    return pd.DataFrame(filas).sort_values("auc_univariado", ascending=False)


def fig_poder(p: pd.DataFrame) -> None:
    p = p.sort_values("auc_univariado")
    fig, ax = plt.subplots(figsize=(7.5, 0.26 * len(p) + 1))
    y = np.arange(len(p))
    ax.barh(y, p.auc_univariado - 0.5, left=0.5, height=0.6, color=AZUL)
    for yi, (val, dr) in enumerate(zip(p.auc_univariado, p.direccion)):
        ax.text(val + 0.003, yi, f"{val:.3f} ({dr})", va="center", fontsize=8, color=TXT)
    ax.set_yticks(y, p.variable, fontsize=8.5)
    ax.set_xlim(0.5, p.auc_univariado.max() + 0.06)
    ax.set_xlabel("AUC del predictor por sí solo (0.5 = no discrimina)\n(+) más valor → más crédito · (−) menos crédito · (cat.) categórica")
    ax.set_title("Poder discriminante individual de cada predictor", loc="left", fontsize=12, color=TXT)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(SAL / "04_poder_univariado.png", dpi=150)
    plt.close(fig)


def correlaciones(d: pd.DataFrame, predictores: list[str]) -> pd.DataFrame:
    num = [v for v in predictores if d[v].dtype != object and v != "REGION"]
    c = d[num].corr(method="spearman")
    pares = [(a, b, c.loc[a, b]) for i, a in enumerate(num) for b in num[i + 1:] if abs(c.loc[a, b]) >= 0.5]
    return pd.DataFrame(pares, columns=["var_1", "var_2", "spearman"]).sort_values("spearman", key=abs, ascending=False)


def main() -> None:
    SAL.mkdir(parents=True, exist_ok=True)
    d = pd.read_parquet(DATOS)
    dicc = pd.read_csv(DICC)
    predictores = dicc[~dicc.tipo.isin(["id", "peso", "objetivo"])].variable.tolist()
    total = 100 * tasa(d)

    por_anio = fig_por_anio(d)
    por_anio.to_csv(SAL / "credito_por_anio.csv")

    d = categorizar(d)
    perfil = tasas_por_grupo(d, {
        "REGION_TXT": "Región natural", "SEXO_MUJER_TXT": "Sexo del productor",
        "EDAD_GRUPO": "Edad", "EDUCACION_GRUPO": "Nivel educativo",
        "LENGUA_NATIVA_TXT": "Lengua materna", "SUPERFICIE_GRUPO": "Superficie total",
    })
    servicios = tasas_por_grupo(d, {
        "ASOCIADO": "Pertenece a una asociación", "ASISTENCIA_TECNICA": "Recibió asistencia técnica",
        "CAPACITACION": "Recibió capacitación", "VENDE_CULTIVOS": "Vende cultivos",
        "VENDE_AGROIND_EXTERIOR": "Vende a agroindustria / exterior", "RIEGO_TECNIFICADO": "Riego tecnificado",
        "USA_FERTILIZANTES": "Usa fertilizantes", "TIENE_PECUARIO": "Tiene animales",
    })
    pd.concat([perfil, servicios]).round(2).to_csv(SAL / "credito_por_grupo.csv", index=False)
    fig_por_grupo(perfil, total, "02_credito_perfil_productor.png", "Acceso a crédito según perfil del productor")
    fig_por_grupo(servicios, total, "03_credito_servicios_mercado.png", "Acceso a crédito según servicios, mercado y tecnología")

    deptos = d.groupby("DEPARTAMENTO").apply(lambda g: pd.Series({
        "n_muestra": len(g), "tasa_credito": 100 * tasa(g)}), include_groups=False).sort_values("tasa_credito")
    deptos.round(2).to_csv(SAL / "credito_por_departamento.csv")

    categoricas = dicc[dicc.tipo == "categórica"].variable.tolist()
    poder = poder_univariado(d, predictores, categoricas)
    poder.to_csv(SAL / "poder_univariado.csv", index=False)
    fig_poder(poder)

    corr = correlaciones(d, predictores)
    corr.round(3).to_csv(SAL / "correlaciones_altas.csv", index=False)

    falt = d[predictores].isna().mean().mul(100).round(1).sort_values(ascending=False)
    falt = falt[falt > 0]

    md = [
        "# Análisis exploratorio · acceso a crédito",
        "",
        f"- Productores en la muestra: **{len(d):,}** · con crédito: **{int(d.ACCESO_CREDITO.sum()):,}** "
        f"({100 * d.ACCESO_CREDITO.mean():.1f} % muestra; **{total:.1f} % ponderado**).",
        f"- Desbalance: 1 productor con crédito por cada {(1 - d.ACCESO_CREDITO.mean()) / d.ACCESO_CREDITO.mean():.1f} sin crédito.",
        f"- Conglomerados/segmentos (`GRUPO_CV`): {d.GRUPO_CV.nunique():,} · departamentos: {d.DEPARTAMENTO.nunique()}.",
        "",
        "## Por año",
        "",
        "![](01_credito_por_anio.png)",
        "",
        por_anio.round(1).to_markdown(),
        "",
        "## Perfil del productor",
        "",
        "![](02_credito_perfil_productor.png)",
        "",
        "## Servicios, mercado y tecnología",
        "",
        "![](03_credito_servicios_mercado.png)",
        "",
        "## Departamentos (ponderado)",
        "",
        f"- Menor acceso: " + ", ".join(f"{k} ({v:.1f} %)" for k, v in deptos.tasa_credito.head(3).items()),
        f"- Mayor acceso: " + ", ".join(f"{k} ({v:.1f} %)" for k, v in deptos.tasa_credito.tail(3)[::-1].items()),
        "",
        "## Poder discriminante individual (AUC univariado)",
        "",
        "![](04_poder_univariado.png)",
        "",
        "## Pares de predictores muy correlacionados (|Spearman| ≥ 0.5)",
        "",
        corr.round(3).to_markdown(index=False) if len(corr) else "Ninguno.",
        "",
        "## Valores faltantes por predictor (%)",
        "",
        falt.to_frame("pct_faltante").to_markdown(),
    ]
    (SAL / "resumen_eda.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Listo -> {SAL}")
    print(poder.head(12).to_string(index=False))
    print(corr.to_string(index=False))


if __name__ == "__main__":
    main()
