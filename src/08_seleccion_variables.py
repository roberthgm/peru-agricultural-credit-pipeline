"""Fase 8 · Selección de ~20 predictores (de 35) usando SOLO el conjunto de entrenamiento.

Procedimiento
  1. Importancia SHAP: XGBoost con hiperparámetros moderados y scale_pos_weight = 1, en CV de 5 pliegues
     agrupada por conglomerado y estratificada. En cada pliegue se calcula la media de |SHAP| sobre la
     validación (contribuciones exactas de XGBoost, pred_contribs). Importancia = promedio de los 5 pliegues.
  2. Redundancia: en cada par de predictores con |Spearman| ≥ 0.70 se elimina el de menor importancia SHAP.
  3. Curva de desempeño: con el ranking resultante se entrena con los k primeros (k = 5 … todos) y se mide
     AUC-PR en la misma CV. Se elige k ∈ {18, 19, 20, 21} con mayor AUC-PR medio.

La prueba no se usa en ningún paso. (El ranking y la curva comparten pliegues: la curva es orientativa;
la evaluación sin sesgo es la prueba de la Fase 9.)

Salidas
  docs/variables_seleccionadas.csv
  reports/seleccion/ (figuras + resumen_seleccion.md)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data" / "processed" / "modelo_credito_50k.parquet"
DICC = RAIZ / "docs" / "variables_modelo_credito.csv"
SALIDA = RAIZ / "docs" / "variables_seleccionadas.csv"
REP = RAIZ / "reports" / "seleccion"
SEMILLA, OBJ, UMBRAL_CORR = 42, "ACCESO_CREDITO", 0.70
RANGO_K = (18, 19, 20, 21)
PARAMS = dict(n_estimators=500, learning_rate=0.03, max_depth=6, min_child_weight=10, subsample=0.8,
              colsample_bytree=0.8, reg_lambda=1.0, scale_pos_weight=1.0)

AZUL, GRIS, TXT, TXT2, GRID, FONDO = "#2a78d6", "#b4b2ab", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10,
})


def modelo() -> xgb.XGBClassifier:
    return xgb.XGBClassifier(tree_method="hist", enable_categorical=True, max_cat_to_onehot=1,
                             n_jobs=12, random_state=SEMILLA, **PARAMS)


def pliegues(X, y, g):
    return list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA).split(X, y, groups=g))


def importancia_shap(X, y, folds) -> pd.Series:
    imp = []
    for a, b in folds:
        m = modelo().fit(X.iloc[a], y.iloc[a])
        contrib = m.get_booster().predict(xgb.DMatrix(X.iloc[b], enable_categorical=True), pred_contribs=True)
        imp.append(np.abs(contrib[:, :-1]).mean(axis=0))
    return pd.Series(np.mean(imp, axis=0), index=X.columns).sort_values(ascending=False)


def cv_auc(X, y, folds, cols) -> tuple[float, float, float]:
    pr, roc = [], []
    for a, b in folds:
        m = modelo().fit(X.iloc[a][cols], y.iloc[a])
        p = m.predict_proba(X.iloc[b][cols])[:, 1]
        pr.append(average_precision_score(y.iloc[b], p))
        roc.append(roc_auc_score(y.iloc[b], p))
    return float(np.mean(pr)), float(np.std(pr)), float(np.mean(roc))


def main() -> None:
    REP.mkdir(parents=True, exist_ok=True)
    dicc = pd.read_csv(DICC)
    predictores = dicc[~dicc.tipo.isin(["id", "peso", "objetivo"])].variable.tolist()
    d = pd.read_parquet(DATOS)
    e = d[d.CONJUNTO == "entrenamiento"].reset_index(drop=True)
    for c in dicc[dicc.tipo == "categórica"].variable:
        e[c] = e[c].astype("category")
    X, y, g = e[predictores], e[OBJ], e.GRUPO_CV
    folds = pliegues(X, y, g)
    print(f"Entrenamiento: {len(e):,} productores · {g.nunique():,} conglomerados · {len(predictores)} predictores", flush=True)

    # 1. Importancia SHAP con los 35
    imp = importancia_shap(X, y, folds)

    # 2. Redundancia
    num = [c for c in predictores if c not in ("REGION", "DEPARTAMENTO")]
    corr = X[num].corr(method="spearman")
    pares, quitar = [], {}
    for i, a in enumerate(num):
        for b in num[i + 1:]:
            r = corr.loc[a, b]
            if abs(r) >= UMBRAL_CORR:
                debil, fuerte = (a, b) if imp[a] < imp[b] else (b, a)
                pares.append({"var_1": a, "var_2": b, "spearman": round(r, 3), "se_elimina": debil, "se_conserva": fuerte})
                quitar.setdefault(debil, f"redundante con {fuerte} (Spearman {r:.2f})")
    ranking = [v for v in imp.index if v not in quitar]

    # 3. Curva de desempeño por número de variables
    ks = sorted(set([5, 8, 10, 12, 15, *RANGO_K, 25, len(ranking)]))
    curva = []
    for k in ks:
        pr, sd, roc = cv_auc(X, y, folds, ranking[:k])
        curva.append({"k": k, "auc_pr_cv": pr, "auc_pr_sd": sd, "auc_roc_cv": roc})
        print(f"  k={k:2d}  AUC-PR {pr:.4f} ± {sd:.4f}  AUC-ROC {roc:.4f}", flush=True)
    pr35, sd35, roc35 = cv_auc(X, y, folds, predictores)
    curva.append({"k": 35, "auc_pr_cv": pr35, "auc_pr_sd": sd35, "auc_roc_cv": roc35, "nota": "todas (incluye redundantes)"})
    curva = pd.DataFrame(curva)
    k_elegido = int(curva[curva.k.isin(RANGO_K)].sort_values("auc_pr_cv", ascending=False).k.iloc[0])
    elegidas = ranking[:k_elegido]

    # Tabla de salida
    tabla = []
    for pos, v in enumerate(imp.index, 1):
        motivo = quitar.get(v) or ("seleccionada" if v in elegidas else f"fuera del top {k_elegido} (puesto {ranking.index(v) + 1} tras quitar redundantes)")
        info = dicc.set_index("variable").loc[v]
        tabla.append({"variable": v, "puesto_shap": pos, "shap_medio_abs": round(float(imp[v]), 5),
                      "seleccionada": int(v in elegidas), "motivo": motivo, "grupo": info.grupo,
                      "tipo": info.tipo, "descripcion": info.descripcion, "fuente_ena": info.fuente_ena})
    tabla = pd.DataFrame(tabla)
    tabla.to_csv(SALIDA, index=False)
    pd.DataFrame(pares).to_csv(REP / "pares_redundantes.csv", index=False)
    curva.to_csv(REP / "curva_numero_variables.csv", index=False)

    # Figuras
    t = tabla.sort_values("shap_medio_abs")
    fig, ax = plt.subplots(figsize=(7.5, 0.25 * len(t) + 1.2))
    colores = [AZUL if s else GRIS for s in t.seleccionada]
    ax.barh(range(len(t)), t.shap_medio_abs, color=colores, height=0.6)
    ax.set_yticks(range(len(t)), t.variable, fontsize=8.5)
    ax.set_xlabel("Importancia SHAP media |valor SHAP| (CV, entrenamiento)")
    ax.set_title(f"Importancia de los 35 predictores · azul = {k_elegido} seleccionados", loc="left", fontsize=11)
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(REP / "01_importancia_shap_35.png", dpi=150)
    plt.close(fig)

    c = curva[curva.k != 35]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    ax.fill_between(c.k, c.auc_pr_cv - c.auc_pr_sd, c.auc_pr_cv + c.auc_pr_sd, color=AZUL, alpha=0.12, lw=0)
    ax.plot(c.k, c.auc_pr_cv, color=AZUL, lw=2, marker="o", ms=7, mec=FONDO, mew=2)
    ax.axhline(pr35, color=TXT2, lw=1, ls=":")
    ax.text(c.k.min(), pr35 + 0.002, f"35 variables: {pr35:.3f}", color=TXT2, fontsize=8)
    sel = c[c.k == k_elegido].iloc[0]
    ax.annotate(f"{k_elegido} variables: {sel.auc_pr_cv:.3f}", (sel.k, sel.auc_pr_cv), xytext=(0, -22),
                textcoords="offset points", ha="center", fontsize=9)
    ax.set_xlabel("Número de predictores (orden por importancia SHAP, sin redundantes)")
    ax.set_ylabel("AUC-PR (CV 5 pliegues agrupados)")
    ax.set_title("¿Cuánto se pierde al reducir variables?", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(REP / "02_curva_numero_variables.png", dpi=150)
    plt.close(fig)

    md = [
        "# Selección de variables",
        "",
        f"- Solo entrenamiento: {len(e):,} productores, {g.nunique():,} conglomerados. La prueba no se usa.",
        f"- XGBoost {PARAMS} · CV 5 pliegues agrupada y estratificada.",
        f"- **Seleccionadas: {k_elegido} de 35.** AUC-PR CV con {k_elegido}: {sel.auc_pr_cv:.4f} vs 35 variables: {pr35:.4f} "
        f"(diferencia {sel.auc_pr_cv - pr35:+.4f}).",
        "",
        "## Pares redundantes (|Spearman| ≥ 0.70)",
        "",
        pd.DataFrame(pares).to_markdown(index=False) if pares else "Ninguno.",
        "",
        "## Curva de desempeño",
        "",
        "![](02_curva_numero_variables.png)",
        "",
        curva.round(4).to_markdown(index=False),
        "",
        "## Ranking de los 35 predictores",
        "",
        "![](01_importancia_shap_35.png)",
        "",
        tabla[["puesto_shap", "variable", "shap_medio_abs", "seleccionada", "motivo"]].to_markdown(index=False),
    ]
    (REP / "resumen_seleccion.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nSeleccionadas ({k_elegido}): {elegidas}")
    print(pd.DataFrame(pares).to_string(index=False))


if __name__ == "__main__":
    main()
