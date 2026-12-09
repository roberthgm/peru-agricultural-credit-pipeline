"""Fase 10 · Interpretación del modelo final (XGBoost v2) con SHAP.

Se usan los valores SHAP exactos de XGBoost (TreeSHAP, `pred_contribs`) sobre el CONJUNTO DE PRUEBA
(9,969 productores que el modelo no vio). Los valores SHAP están en escala log-odds; además se reportan
efectos en PUNTOS PORCENTUALES de probabilidad con dependencia parcial (cambiar una variable para todos
los productores y medir el cambio medio de la probabilidad predicha).

Salidas: reports/shap/ (figuras, tablas CSV para el dashboard, resumen_shap.md)
         data/processed/shap_v2_prueba.parquet (valores SHAP por productor)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost as xgb
from matplotlib.colors import LinearSegmentedColormap

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data" / "processed" / "modelo_credito_50k.parquet"
MODELO = RAIZ / "models" / "xgb_credito_v2.json"
SEL = RAIZ / "docs" / "variables_seleccionadas.csv"
DICC = RAIZ / "docs" / "variables_modelo_credito.csv"
REP = RAIZ / "reports" / "shap"
OBJ = "ACCESO_CREDITO"

AZUL, NARANJA, GRIS = "#2a78d6", "#eb6834", "#b4b2ab"
TXT, TXT2, GRID, FONDO = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
CMAP = LinearSegmentedColormap.from_list("bajo_alto", [AZUL, GRIS, NARANJA])
plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10,
})

DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho", "06": "Cajamarca",
    "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco", "11": "Ica", "12": "Junín",
    "13": "La Libertad", "14": "Lambayeque", "15": "Lima", "16": "Loreto", "17": "Madre de Dios",
    "18": "Moquegua", "19": "Pasco", "20": "Piura", "21": "Puno", "22": "San Martín", "23": "Tacna",
    "24": "Tumbes", "25": "Ucayali",
}
REGIONES = {1: "Costa", 2: "Sierra", 3: "Selva"}
ETIQUETAS = {
    "SUP_COSECHADA_HA": "Superficie cosechada (ha)", "DEPARTAMENTO": "Departamento", "EDAD": "Edad",
    "TAM_HOGAR": "Tamaño del hogar", "USA_FERTILIZANTES": "Usa fertilizantes", "EDUCACION": "Nivel educativo",
    "USA_PLAGUICIDAS": "Usa plaguicidas", "SUP_TOTAL_HA": "Superficie total (ha)",
    "PCT_CULTIVOS_RIEGO": "% cultivos con riego", "PCT_CULTIVOS_VENDIDOS": "% cultivos vendidos",
    "REGION": "Región natural", "VENDE_LIMA_REGIONAL": "Vende a mercados regionales/Lima", "ASOCIADO": "Asociado",
    "ARRIENDA_TIERRA": "Arrienda tierra", "CAPACITACION": "Recibió capacitación", "N_PARCELAS": "Nº de parcelas",
    "N_ESPECIES_PECUARIAS": "Nº de especies pecuarias", "USA_INFO_PRECIOS": "Usa información de precios",
}


def cargar():
    d = pd.read_parquet(DATOS)
    dicc = pd.read_csv(DICC)
    for c in dicc[dicc.tipo == "categórica"].variable:  # igual que en el entrenamiento
        d[c] = d[c].astype("category")
    sel = pd.read_csv(SEL)
    pred = sel[sel.seleccionada == 1].sort_values("puesto_shap").variable.tolist()
    tipos = dicc.set_index("variable").tipo
    m = xgb.XGBClassifier()
    m.load_model(MODELO)
    return d, pred, tipos, m


def shap_valores(m, X):
    contrib = m.get_booster().predict(xgb.DMatrix(X, enable_categorical=True), pred_contribs=True)
    sv = pd.DataFrame(contrib[:, :-1], columns=X.columns, index=X.index)
    base = float(contrib[0, -1])
    p = m.predict_proba(X)[:, 1]
    margen = sv.sum(axis=1) + base
    assert np.allclose(1 / (1 + np.exp(-margen)), p, atol=1e-4), "SHAP no reconstruye la predicción"
    return sv, base, p


def numerico(X: pd.DataFrame) -> pd.DataFrame:
    return X.apply(lambda s: s.cat.codes.astype(float) if isinstance(s.dtype, pd.CategoricalDtype) else s.astype(float))


# ───────────────────────────── figuras ─────────────────────────────
def fig_importancia(imp: pd.Series):
    s = imp.sort_values()
    fig, ax = plt.subplots(figsize=(7.5, 0.32 * len(s) + 1))
    ax.barh(range(len(s)), s.values, color=AZUL, height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + s.max() * 0.01, i, f"{v:.3f}", va="center", fontsize=8.5)
    ax.set_yticks(range(len(s)), [ETIQUETAS[v] for v in s.index], fontsize=9)
    ax.set_xlabel("Importancia media |SHAP| (log-odds) · conjunto de prueba")
    ax.set_title("¿Qué variables pesan más en la predicción del acceso a crédito?", loc="left", fontsize=11)
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, s.max() * 1.15)
    fig.tight_layout()
    fig.savefig(REP / "01_importancia_global.png", dpi=150)
    plt.close(fig)


def fig_beeswarm(sv: pd.DataFrame, Xn: pd.DataFrame, orden: list[str], categoricas: list[str]):
    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(8, 0.4 * len(orden) + 1.5))
    for i, v in enumerate(orden[::-1]):
        x = sv[v].to_numpy()
        val = Xn[v].to_numpy()
        lo, hi = np.nanpercentile(val, [5, 95])
        col = np.clip((val - lo) / (hi - lo if hi > lo else 1), 0, 1)
        y = i + rng.uniform(-0.3, 0.3, len(x)) * np.clip(np.abs(x) * 3, 0.15, 1)
        idx = rng.choice(len(x), size=min(4000, len(x)), replace=False)
        if v in categoricas:  # sin orden: el código no es "bajo" ni "alto"
            ax.scatter(x[idx], y[idx], color=GRIS, s=4, alpha=0.6, linewidths=0, rasterized=True)
        else:
            ax.scatter(x[idx], y[idx], c=col[idx], cmap=CMAP, s=4, alpha=0.6, linewidths=0, rasterized=True)
    ax.axvline(0, color=TXT2, lw=1)
    ax.set_yticks(range(len(orden)), [ETIQUETAS[v] for v in orden[::-1]], fontsize=9)
    ax.set_xlabel("Valor SHAP (log-odds) · ← reduce   |   aumenta → la probabilidad de crédito")
    ax.set_title("Dirección del efecto de cada variable (cada punto = un productor)\n"
                 "gris = variable categórica (departamento, región): sin orden bajo/alto", loc="left", fontsize=10.5)
    sm = plt.cm.ScalarMappable(cmap=CMAP)
    cb = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.01, ticks=[0, 1])
    cb.ax.set_yticklabels(["bajo", "alto"])
    cb.set_label("Valor de la variable", color=TXT2)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(REP / "02_beeswarm.png", dpi=150)
    plt.close(fig)


def fig_dependencia(sv, X, variables):
    fig, axes = plt.subplots(2, 3, figsize=(11, 6.4))
    for ax, v in zip(axes.flat, variables):
        x = X[v].astype(float)
        logx = v in ("SUP_COSECHADA_HA", "SUP_TOTAL_HA")
        xp = np.log10(x + 0.01) if logx else x
        ax.scatter(xp, sv[v], s=3, alpha=0.15, color=AZUL, linewidths=0, rasterized=True)
        bins = pd.qcut(xp, 15, duplicates="drop") if xp.nunique() > 15 else xp
        t = pd.DataFrame({"x": xp, "s": sv[v]}).groupby(bins, observed=True).mean()
        ax.plot(t.x, t.s, color=NARANJA, lw=2)
        ax.axhline(0, color=TXT2, lw=0.8)
        ax.set_title(ETIQUETAS[v], loc="left", fontsize=10)
        if logx:
            ticks = [0.01, 0.1, 1, 10, 100]
            ax.set_xticks(np.log10(np.array(ticks) + 0.01), [str(t) for t in ticks])
        ax.set_ylabel("SHAP (log-odds)", fontsize=8)
    fig.suptitle("Forma del efecto: cómo cambia el aporte al crédito según el valor (línea = promedio)",
                 x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(REP / "03_dependencia.png", dpi=150)
    plt.close(fig)


def fig_barras(serie: pd.Series, nombre: str, titulo: str, xlabel: str, fmt="{:+.1f}"):
    s = serie.sort_values()
    fig, ax = plt.subplots(figsize=(8.5, 0.3 * len(s) + 1.3))
    colores = [NARANJA if v > 0 else AZUL for v in s.values]
    ax.barh(range(len(s)), s.values, color=colores, height=0.6)
    span = s.abs().max()
    for i, v in enumerate(s.values):
        ax.text(v + (span * 0.015 if v >= 0 else -span * 0.015), i, fmt.format(v), va="center",
                ha="left" if v >= 0 else "right", fontsize=8.5)
    ax.axvline(0, color=TXT2, lw=1)
    ax.set_yticks(range(len(s)), s.index, fontsize=9)
    ax.set_xlim(-span * 1.25 if s.min() < 0 else 0, span * 1.25)
    ax.set_xlabel(xlabel)
    ax.set_title(titulo, loc="left", fontsize=11)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(REP / nombre, dpi=150)
    plt.close(fig)


def fig_caso(sv_fila, x_fila, base, p, titulo, nombre):
    s = sv_fila.reindex(sv_fila.abs().sort_values(ascending=False).index)[:10][::-1]
    otros = sv_fila.sum() - s.sum()
    etiquetas = []
    for v in s.index:
        val = x_fila[v]
        if v == "DEPARTAMENTO":
            val = DEPARTAMENTOS.get(str(val), val)
        elif v == "REGION":
            val = REGIONES.get(int(val), val)
        elif isinstance(val, float):
            val = f"{val:.2f}".rstrip("0").rstrip(".")
        etiquetas.append(f"{ETIQUETAS[v]} = {val}")
    fig, ax = plt.subplots(figsize=(7.8, 4.6))
    ax.barh(range(len(s)), s.values, color=[NARANJA if v > 0 else AZUL for v in s.values], height=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + (0.02 if v >= 0 else -0.02), i, f"{v:+.2f}", va="center", ha="left" if v >= 0 else "right", fontsize=8.5)
    ax.axvline(0, color=TXT2, lw=1)
    ax.set_yticks(range(len(s)), etiquetas, fontsize=8.5)
    lim = s.abs().max() * 1.35
    ax.set_xlim(-lim, lim)
    ax.set_xlabel(f"Aporte SHAP (log-odds) · resto de variables: {otros:+.2f}")
    p_base = 1 / (1 + np.exp(-base))
    ax.set_title(f"{titulo}\nProbabilidad predicha {100 * p:.1f} % (promedio {100 * p_base:.1f} %)", loc="left", fontsize=10.5)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(REP / nombre, dpi=150)
    plt.close(fig)


# ───────────────────────────── principal ─────────────────────────────
def main() -> None:
    REP.mkdir(parents=True, exist_ok=True)
    d, pred, tipos, m = cargar()
    t = d[d.CONJUNTO == "prueba"].copy()
    X = t[pred]
    sv, base, p = shap_valores(m, X)
    Xn = numerico(X)

    # 1. Importancia global
    imp = sv.abs().mean().sort_values(ascending=False)
    imp.rename("shap_medio_abs").to_frame().assign(etiqueta=lambda x: x.index.map(ETIQUETAS)).to_csv(REP / "importancia_global.csv")
    fig_importancia(imp)
    fig_beeswarm(sv, Xn, imp.index.tolist(), [v for v in pred if tipos[v] == "categórica"])

    # 2. Dependencia de variables numéricas
    numericas = [v for v in imp.index if tipos[v] in ("numérica", "ordinal")][:6]
    fig_dependencia(sv, X, numericas)

    # 3. Efecto en puntos porcentuales (dependencia parcial) de las binarias
    binarias = [v for v in pred if tipos[v] == "binaria"]
    efectos = {}
    for v in binarias:
        X1, X0 = X.copy(), X.copy()
        X1[v], X0[v] = 1, 0
        efectos[ETIQUETAS[v]] = 100 * (m.predict_proba(X1)[:, 1] - m.predict_proba(X0)[:, 1]).mean()
    efectos = pd.Series(efectos).sort_values(ascending=False)
    efectos.rename("efecto_pp").to_csv(REP / "efecto_binarias_pp.csv")
    fig_barras(efectos, "04_efecto_binarias.png", "Efecto promedio de cada práctica o servicio",
               "Cambio en la probabilidad de crédito al pasar de No a Sí (puntos porcentuales)")

    # Efecto de variables numéricas: probabilidad media al fijar percentil 25 vs 75
    num_ef = {}
    for v in numericas:
        q25, q75 = X[v].quantile([0.25, 0.75])
        if q25 == q75:
            continue
        Xa, Xb = X.copy(), X.copy()
        Xa[v], Xb[v] = q25, q75
        num_ef[f"{ETIQUETAS[v]} ({q25:g} → {q75:g})"] = 100 * (m.predict_proba(Xb)[:, 1] - m.predict_proba(Xa)[:, 1]).mean()
    num_ef = pd.Series(num_ef)
    num_ef.rename("efecto_pp_p25_p75").to_csv(REP / "efecto_numericas_pp.csv")

    # 4. Departamentos y regiones
    dep = pd.DataFrame({"shap": sv.DEPARTAMENTO, "dep": X.DEPARTAMENTO.astype(str).map(DEPARTAMENTOS)}) \
        .groupby("dep").shap.mean().sort_values()
    dep.rename("shap_medio").to_csv(REP / "efecto_departamento.csv")
    fig_barras(dep, "05_efecto_departamento.png", "Efecto del departamento (a igualdad de las demás variables)",
               "SHAP medio del departamento (log-odds) · + favorece, − dificulta el crédito", fmt="{:+.2f}")

    reg = sv.abs().groupby(X.REGION.astype(int).map(REGIONES)).mean().T
    reg = reg.loc[imp.index]
    reg.index = reg.index.map(ETIQUETAS)
    reg.round(4).to_csv(REP / "importancia_por_region.csv")
    rank_reg = reg.rank(ascending=False).astype(int)

    # Puno
    puno = t.DEPARTAMENTO.astype(str) == "21"
    imp_puno = sv[puno.values].abs().mean().sort_values(ascending=False)
    imp_puno.index = imp_puno.index.map(ETIQUETAS)

    # 5. Casos individuales
    t = t.assign(p=p)
    casos = {
        "06_caso_alta_probabilidad.png": ("Productor con crédito y alta probabilidad", t[t[OBJ] == 1].p.idxmax()),
        "07_caso_baja_probabilidad.png": ("Productor sin crédito y baja probabilidad", t[(t[OBJ] == 0)].p.sub(0.02).abs().idxmin()),
        "08_caso_puno.png": ("Productor de Puno con crédito", t[puno & (t[OBJ] == 1)].p.sub(t[puno & (t[OBJ] == 1)].p.median()).abs().idxmin()),
    }
    for nombre, (titulo, i) in casos.items():
        fig_caso(sv.loc[i], X.loc[i], base, t.loc[i, "p"], titulo, nombre)

    # 6. Exportar valores SHAP
    out = pd.concat([t[["ANIO", "K_PROD", "REGION", "DEPARTAMENTO", OBJ, "p"]].reset_index(drop=True),
                     sv.add_prefix("SHAP_").reset_index(drop=True)], axis=1)
    out["DEPARTAMENTO"] = out.DEPARTAMENTO.astype(str)
    out.to_parquet(RAIZ / "data" / "processed" / "shap_v2_prueba.parquet", index=False)

    md = [
        "# Interpretación SHAP · modelo final XGBoost v2",
        "",
        f"- Conjunto de prueba: {len(t):,} productores · {len(pred)} predictores · probabilidad media predicha "
        f"{100 * p.mean():.1f} % (observada {100 * t[OBJ].mean():.1f} %).",
        "- SHAP exacto de XGBoost (TreeSHAP); se verificó que reconstruye cada predicción.",
        "",
        "## Importancia global", "", "![](01_importancia_global.png)", "",
        imp.rename("|SHAP| medio").rename(index=ETIQUETAS).round(4).to_frame().to_markdown(), "",
        "## Dirección del efecto", "", "![](02_beeswarm.png)", "",
        "## Forma del efecto (variables numéricas)", "", "![](03_dependencia.png)", "",
        "Efecto de pasar del percentil 25 al 75 (puntos porcentuales de probabilidad, promedio):", "",
        num_ef.round(2).rename("pp").to_frame().to_markdown(), "",
        "## Prácticas y servicios (dependencia parcial)", "", "![](04_efecto_binarias.png)", "",
        efectos.round(2).rename("pp").to_frame().to_markdown(), "",
        "## Departamento", "", "![](05_efecto_departamento.png)", "",
        "## Importancia por región (|SHAP| medio y puesto)", "",
        reg.round(3).astype(str).add(" (#").add(rank_reg.astype(str)).add(")").to_markdown(), "",
        f"## Puno ({int(puno.sum())} productores en prueba)", "",
        imp_puno.round(4).rename("|SHAP| medio").head(8).to_frame().to_markdown(), "",
        "## Casos individuales", "",
        "![](06_caso_alta_probabilidad.png)", "", "![](07_caso_baja_probabilidad.png)", "", "![](08_caso_puno.png)",
    ]
    (REP / "resumen_shap.md").write_text("\n".join(md), encoding="utf-8")
    print(imp.round(4).to_string())
    print(num_ef.round(2).to_string())
    print(efectos.round(2).to_string())
    print(dep.round(3).to_string())
    print(rank_reg.to_string())
    print(imp_puno.head(8).round(4).to_string())


if __name__ == "__main__":
    main()
