"""Fase 6 · Modelo de clasificación XGBoost para ACCESO_CREDITO.

Diseño de validación
  1. Prueba (20 %): se separa ANTES de todo con StratifiedGroupKFold agrupando por
     conglomerado/segmento (GRUPO_CV). Ningún productor de un mismo conglomerado queda
     a la vez en entrenamiento y en prueba. Solo se usa al final.
  2. Ajuste de hiperparámetros: búsqueda aleatoria con validación cruzada de 5 grupos,
     agrupada por conglomerado y estratificada, sobre el 80 % de entrenamiento.
     Métrica de selección: AUC-PR (average precision), adecuada para clases desbalanceadas.
  3. Desbalance: scale_pos_weight es un hiperparámetro más (1 = sin ponderar,
     √ratio, ratio), así la búsqueda decide si ponderar ayuda. No se usa SMOTE.
  4. Umbral de decisión: el que maximiza F1 en las predicciones fuera de muestra (OOF)
     de la validación cruzada. Nunca se elige con la prueba.
  5. Referencia: clasificador trivial que predice la prevalencia (DummyClassifier).

El factor de expansión NO se usa para entrenar (el modelo aprende de la muestra);
se reportan además métricas ponderadas con FACTOR_EXP en la prueba.

Salidas
  reports/modelo/            métricas, curvas, resultados de la búsqueda, resumen .md
  models/xgb_credito.json    modelo final (no se sube a git)
  data/processed/predicciones_xgb.parquet

Uso
  Versión 1 (217,535 productores, 35 predictores, scale_pos_weight en la búsqueda):
    python src/06_modelo_xgboost.py
  Versión 2 (muestra limpia de 50k con partición fija, 18 predictores, scale_pos_weight = 1):
    python src/06_modelo_xgboost.py --datos data/processed/modelo_credito_50k.parquet \
        --variables docs/variables_seleccionadas.csv --spw 1 --salida reports/modelo_v2 --nombre xgb_credito_v2
  Prueba rápida:  --muestra 20000 --iter 3
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import loguniform, randint, uniform
from sklearn.dummy import DummyClassifier
from sklearn.metrics import (
    accuracy_score, average_precision_score, balanced_accuracy_score, brier_score_loss,
    cohen_kappa_score, f1_score, log_loss, matthews_corrcoef, precision_recall_curve,
    precision_score, recall_score, roc_auc_score, roc_curve,
)
from sklearn.model_selection import RandomizedSearchCV, StratifiedGroupKFold
from xgboost import XGBClassifier

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data" / "processed" / "modelo_credito.parquet"
DICC = RAIZ / "docs" / "variables_modelo_credito.csv"
SAL = RAIZ / "reports" / "modelo"
MODELOS = RAIZ / "models"
SEMILLA = 42
OBJ = "ACCESO_CREDITO"

AZUL, TXT, TXT2, GRID, FONDO = "#2a78d6", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
plt.rcParams.update({
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": GRID, "axes.labelcolor": TXT2, "xtick.color": TXT2, "ytick.color": TXT2,
    "text.color": TXT, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10,
})


# ───────────────────────────── datos ─────────────────────────────
def cargar(muestra: int, datos: Path, variables: Path | None) -> tuple[pd.DataFrame, list[str]]:
    d = pd.read_parquet(datos)
    dicc = pd.read_csv(DICC)
    predictores = dicc[~dicc.tipo.isin(["id", "peso", "objetivo"])].variable.tolist()
    if variables:
        sel = pd.read_csv(variables)
        predictores = sel[sel.seleccionada == 1].sort_values("puesto_shap").variable.tolist()
    for c in dicc[dicc.tipo == "categórica"].variable:
        d[c] = d[c].astype("category")
    if muestra:
        grupos = d.GRUPO_CV.drop_duplicates().sample(frac=1, random_state=SEMILLA)
        acum = d.groupby("GRUPO_CV").size().loc[grupos].cumsum()
        d = d[d.GRUPO_CV.isin(acum[acum <= muestra].index)]
    return d.reset_index(drop=True), predictores


def separar_prueba(d: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    if "CONJUNTO" in d:  # partición fija definida en la limpieza (Fase 7)
        return np.flatnonzero(d.CONJUNTO == "entrenamiento"), np.flatnonzero(d.CONJUNTO == "prueba")
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    ent, pru = next(sgkf.split(d, d[OBJ], groups=d.GRUPO_CV))
    assert not set(d.GRUPO_CV.iloc[ent]) & set(d.GRUPO_CV.iloc[pru])
    return ent, pru


# ───────────────────────────── métricas ─────────────────────────────
def metricas(y, p, umbral: float, w=None) -> dict:
    yhat = (p >= umbral).astype(int)
    tn = ((yhat == 0) & (y == 0)).sum()
    fp = ((yhat == 1) & (y == 0)).sum()
    return {
        "AUC-ROC": roc_auc_score(y, p, sample_weight=w),
        "AUC-PR": average_precision_score(y, p, sample_weight=w),
        "Balanced accuracy": balanced_accuracy_score(y, yhat, sample_weight=w),
        "F1 (con crédito)": f1_score(y, yhat, sample_weight=w, zero_division=0),
        "Precisión (con crédito)": precision_score(y, yhat, sample_weight=w, zero_division=0),
        "Recall / sensibilidad": recall_score(y, yhat, sample_weight=w, zero_division=0),
        "Especificidad": tn / (tn + fp) if w is None else
            np.sum(w[(yhat == 0) & (y == 0)]) / np.sum(w[y == 0]),
        "MCC": matthews_corrcoef(y, yhat, sample_weight=w),
        "Kappa de Cohen": cohen_kappa_score(y, yhat, sample_weight=w),
        "Accuracy": accuracy_score(y, yhat, sample_weight=w),
        "Brier": brier_score_loss(y, p, sample_weight=w),
        "Log-loss": log_loss(y, np.clip(p, 1e-6, 1 - 1e-6), sample_weight=w),
    }


def umbral_f1(y, p) -> float:
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2 * prec * rec / np.clip(prec + rec, 1e-12, None)
    return float(thr[np.nanargmax(f1[:-1])])


# ───────────────────────────── modelo ─────────────────────────────
def base_xgb(**kw) -> XGBClassifier:
    return XGBClassifier(
        tree_method="hist", enable_categorical=True, max_cat_to_onehot=1,
        eval_metric="aucpr", n_jobs=12, random_state=SEMILLA, **kw,
    )


def buscar(X, y, grupos, n_iter: int, spw: float | None = None) -> RandomizedSearchCV:
    ratio = (y == 0).sum() / (y == 1).sum()
    espacio = {
        "n_estimators": randint(200, 1001),
        "learning_rate": loguniform(0.02, 0.2),
        "max_depth": randint(3, 10),
        "min_child_weight": loguniform(1, 50),
        "subsample": uniform(0.6, 0.4),
        "colsample_bytree": uniform(0.5, 0.5),
        "gamma": uniform(0, 5),
        "reg_lambda": loguniform(0.1, 20),
        "reg_alpha": loguniform(1e-3, 5),
        "scale_pos_weight": [spw] if spw is not None else [1.0, float(np.sqrt(ratio)), float(ratio)],
    }
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    busq = RandomizedSearchCV(
        base_xgb(), espacio, n_iter=n_iter, cv=cv, n_jobs=1, random_state=SEMILLA, refit=False,
        scoring={"AUC-PR": "average_precision", "AUC-ROC": "roc_auc", "Balanced accuracy": "balanced_accuracy"},
        return_train_score=True, verbose=2,
    )
    busq.fit(X, y, groups=grupos)
    return busq


def oof(X, y, grupos, params) -> tuple[np.ndarray, np.ndarray]:
    """Predicciones fuera de muestra con los mejores hiperparámetros (mismos 5 grupos)."""
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    p = np.zeros(len(y))
    pliegue = np.zeros(len(y), dtype=int)
    for k, (a, b) in enumerate(cv.split(X, y, groups=grupos)):
        m = base_xgb(**params).fit(X.iloc[a], y.iloc[a])
        p[b] = m.predict_proba(X.iloc[b])[:, 1]
        pliegue[b] = k
    return p, pliegue


# ───────────────────────────── figuras ─────────────────────────────
def fig_curvas(y, p, umbral, prev, sufijo=""):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
    fpr, tpr, thr = roc_curve(y, p)
    a1.plot(fpr, tpr, color=AZUL, lw=2)
    a1.plot([0, 1], [0, 1], color=TXT2, lw=1, ls=":")
    i = np.argmin(np.abs(thr - umbral))
    a1.plot(fpr[i], tpr[i], "o", color=AZUL, ms=8, mec=FONDO, mew=2)
    a1.annotate(f"umbral {umbral:.2f}", (fpr[i], tpr[i]), xytext=(10, -14), textcoords="offset points", fontsize=8.5)
    a1.set(xlabel="1 − especificidad (falsos positivos)", ylabel="Sensibilidad (recall)", xlim=(0, 1), ylim=(0, 1.01))
    a1.set_title(f"Curva ROC · AUC = {roc_auc_score(y, p):.3f}", loc="left", fontsize=11)
    a1.text(0.55, 0.42, "azar", color=TXT2, fontsize=8, rotation=38)

    prec, rec, thr = precision_recall_curve(y, p)
    a2.plot(rec, prec, color=AZUL, lw=2)
    a2.axhline(prev, color=TXT2, lw=1, ls=":")
    a2.text(0.98, prev + 0.015, f"azar = prevalencia ({prev:.3f})", color=TXT2, fontsize=8, ha="right")
    j = np.argmin(np.abs(thr - umbral))
    a2.plot(rec[j], prec[j], "o", color=AZUL, ms=8, mec=FONDO, mew=2)
    a2.annotate(f"umbral {umbral:.2f}", (rec[j], prec[j]), xytext=(8, 8), textcoords="offset points", fontsize=8.5)
    a2.set(xlabel="Recall (con crédito)", ylabel="Precisión (con crédito)", xlim=(0, 1), ylim=(0, 1.01))
    a2.set_title(f"Curva precisión–recall · AUC-PR = {average_precision_score(y, p):.3f}", loc="left", fontsize=11)
    fig.suptitle("XGBoost · conjunto de prueba", x=0.01, ha="left", fontsize=12)
    fig.tight_layout()
    fig.savefig(SAL / f"01_curvas_roc_pr{sufijo}.png", dpi=150)
    plt.close(fig)


def fig_calibracion(y, p, sufijo=""):
    bins = np.quantile(p, np.linspace(0, 1, 11))
    idx = np.clip(np.digitize(p, bins[1:-1]), 0, 9)
    t = pd.DataFrame({"y": y, "p": p, "b": idx}).groupby("b").mean()
    fig, ax = plt.subplots(figsize=(5, 4.6))
    ax.plot([0, 1], [0, 1], color=TXT2, lw=1, ls=":")
    ax.plot(t.p, t.y, color=AZUL, lw=2, marker="o", ms=8, mec=FONDO, mew=2)
    lim = max(t.p.max(), t.y.max()) * 1.08
    ax.set(xlim=(0, lim), ylim=(0, lim), xlabel="Probabilidad predicha (promedio por decil)",
           ylabel="Proporción observada con crédito")
    ax.set_title("Calibración por deciles · prueba", loc="left", fontsize=11)
    ax.text(lim * 0.62, lim * 0.55, "calibración perfecta", color=TXT2, fontsize=8, rotation=42)
    fig.tight_layout()
    fig.savefig(SAL / f"02_calibracion{sufijo}.png", dpi=150)
    plt.close(fig)


def fig_matriz(y, yhat, sufijo=""):
    m = pd.crosstab(pd.Series(y, name="real"), pd.Series(yhat, name="pred")).reindex(index=[0, 1], columns=[0, 1], fill_value=0)
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    ax.imshow(m.values, cmap="Blues", vmin=0, vmax=m.values.max() * 1.4)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{m.values[i, j]:,}\n({100 * m.values[i, j] / m.values[i].sum():.1f} % de la fila)",
                    ha="center", va="center", fontsize=9, color=TXT)
    ax.set_xticks([0, 1], ["Sin crédito", "Con crédito"])
    ax.set_yticks([0, 1], ["Sin crédito", "Con crédito"])
    ax.set_xlabel("Predicción")
    ax.set_ylabel("Real")
    ax.grid(False)
    ax.set_title("Matriz de confusión · prueba", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(SAL / f"03_matriz_confusion{sufijo}.png", dpi=150)
    plt.close(fig)


# ───────────────────────────── principal ─────────────────────────────
def main() -> None:
    global SAL
    ap = argparse.ArgumentParser()
    ap.add_argument("--iter", type=int, default=40, help="combinaciones de hiperparámetros a probar")
    ap.add_argument("--muestra", type=int, default=0, help="nº aprox. de productores (0 = todos)")
    ap.add_argument("--datos", type=Path, default=DATOS)
    ap.add_argument("--variables", type=Path, default=None, help="CSV con columna 'seleccionada'")
    ap.add_argument("--spw", type=float, default=None, help="fijar scale_pos_weight (por defecto se busca)")
    ap.add_argument("--salida", type=Path, default=SAL)
    ap.add_argument("--nombre", default="xgb_credito")
    args = ap.parse_args()
    SAL = args.salida if args.salida.is_absolute() else RAIZ / args.salida
    sufijo = "_prueba" if args.muestra else ""
    SAL.mkdir(parents=True, exist_ok=True)
    MODELOS.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    datos = args.datos if args.datos.is_absolute() else RAIZ / args.datos
    variables = (args.variables if args.variables.is_absolute() else RAIZ / args.variables) if args.variables else None
    d, predictores = cargar(args.muestra, datos, variables)
    ent, pru = separar_prueba(d)
    X, y, g = d[predictores], d[OBJ], d.GRUPO_CV
    Xe, ye, ge = X.iloc[ent], y.iloc[ent], g.iloc[ent]
    Xp, yp = X.iloc[pru], y.iloc[pru].to_numpy()
    wp = d["FACTOR_EXP_MUESTRA" if "FACTOR_EXP_MUESTRA" in d else "FACTOR_EXP"].iloc[pru].to_numpy()
    print(f"Entrenamiento: {len(ent):,} ({ye.mean():.3f} con crédito, {ge.nunique():,} grupos) · "
          f"Prueba: {len(pru):,} ({yp.mean():.3f}, {g.iloc[pru].nunique():,} grupos) · {len(predictores)} predictores", flush=True)

    # 1. Búsqueda de hiperparámetros
    busq = buscar(Xe, ye, ge, args.iter, args.spw)
    res = pd.DataFrame(busq.cv_results_)
    cols = ["rank_test_AUC-PR", "mean_test_AUC-PR", "std_test_AUC-PR", "mean_train_AUC-PR",
            "mean_test_AUC-ROC", "std_test_AUC-ROC", "mean_test_Balanced accuracy", "mean_fit_time"] + \
           [c for c in res.columns if c.startswith("param_")]
    res[cols].sort_values("rank_test_AUC-PR").to_csv(SAL / f"busqueda_hiperparametros{sufijo}.csv", index=False)
    mejor = res.loc[res["rank_test_AUC-PR"].idxmin()]
    params = {k: (v.item() if hasattr(v, "item") else v) for k, v in mejor.params.items()}
    print(f"Mejor AUC-PR CV: {mejor['mean_test_AUC-PR']:.4f} ± {mejor['std_test_AUC-PR']:.4f} · {params}", flush=True)

    # Efecto de ponderar la clase minoritaria (mejor resultado por valor de scale_pos_weight)
    pond = res.groupby("param_scale_pos_weight")[["mean_test_AUC-PR", "mean_test_AUC-ROC", "mean_test_Balanced accuracy"]].max()

    # 2. Predicciones fuera de muestra -> umbral y estabilidad por pliegue
    p_oof, pliegue = oof(Xe, ye, ge, params)
    umbral = umbral_f1(ye.to_numpy(), p_oof)
    por_pliegue = pd.DataFrame([metricas(ye.to_numpy()[pliegue == k], p_oof[pliegue == k], umbral) for k in range(5)])
    estab = por_pliegue.agg(["mean", "std"]).T

    # 3. Modelo final con todo el entrenamiento -> prueba
    modelo = base_xgb(**params).fit(Xe, ye)
    modelo.save_model(MODELOS / f"{args.nombre}{sufijo}.json")
    pp = modelo.predict_proba(Xp)[:, 1]

    dummy = DummyClassifier(strategy="prior").fit(Xe, ye)
    pd_ = dummy.predict_proba(Xp)[:, 1]
    tabla = pd.DataFrame({
        f"XGBoost (umbral {umbral:.3f})": metricas(yp, pp, umbral),
        "XGBoost (umbral 0.5)": metricas(yp, pp, 0.5),
        f"XGBoost ponderado FACTOR_EXP (umbral {umbral:.3f})": metricas(yp, pp, umbral, wp),
        "Referencia trivial (prevalencia)": metricas(yp, pd_, 0.5),
    })
    tabla.round(4).to_csv(SAL / f"metricas_prueba{sufijo}.csv")

    # 4. Desempeño por año y región en la prueba
    dp = d.iloc[pru].assign(p=pp)
    sub = []
    for col in ["ANIO", "REGION"]:
        for k, s in dp.groupby(col, observed=True):
            if s[OBJ].nunique() < 2:
                continue
            m = metricas(s[OBJ].to_numpy(), s.p.to_numpy(), umbral)
            sub.append({"grupo": col, "valor": str(k), "n": len(s), "prevalencia": s[OBJ].mean(),
                        **{x: m[x] for x in ["AUC-ROC", "AUC-PR", "Balanced accuracy", "F1 (con crédito)", "MCC"]}})
    sub = pd.DataFrame(sub)
    sub["valor"] = sub.apply(lambda r: {"1": "Costa", "2": "Sierra", "3": "Selva"}.get(r.valor, r.valor) if r.grupo == "REGION" else r.valor, axis=1)
    sub.round(4).to_csv(SAL / f"metricas_por_anio_region{sufijo}.csv", index=False)

    # 5. Figuras y predicciones
    fig_curvas(yp, pp, umbral, yp.mean(), sufijo)
    fig_calibracion(yp, pp, sufijo)
    fig_matriz(yp, (pp >= umbral).astype(int), sufijo)
    pd.DataFrame({"ANIO": d.ANIO.iloc[pru], "K_PROD": d.K_PROD.iloc[pru], "y": yp, "p": pp}).to_parquet(
        RAIZ / "data" / "processed" / f"predicciones_{args.nombre}{sufijo}.parquet", index=False)
    (SAL / f"mejores_hiperparametros{sufijo}.json").write_text(json.dumps(
        {"params": params, "umbral_f1_oof": umbral, "cv_auc_pr": mejor["mean_test_AUC-PR"],
         "cv_auc_pr_sd": mejor["std_test_AUC-PR"], "n_iter": args.iter}, indent=2), encoding="utf-8")

    minutos = (time.time() - t0) / 60
    md = [
        "# Resultados · XGBoost para acceso a crédito",
        "",
        f"- Entrenamiento: **{len(ent):,}** productores ({ge.nunique():,} conglomerados) · "
        f"prueba: **{len(pru):,}** ({g.iloc[pru].nunique():,} conglomerados, sin solapamiento).",
        f"- Datos: `{datos.relative_to(RAIZ)}` · predictores: {', '.join(predictores)}",
        f"- {len(predictores)} predictores · búsqueda aleatoria de {args.iter} combinaciones × 5 pliegues "
        f"agrupados y estratificados · {minutos:.0f} min.",
        f"- Umbral de decisión (máximo F1 en predicciones fuera de muestra): **{umbral:.3f}**.",
        "",
        "## Métricas en la prueba",
        "",
        tabla.round(3).to_markdown(),
        "",
        "![](01_curvas_roc_pr%s.png)" % sufijo,
        "",
        "## Estabilidad en validación cruzada (5 pliegues agrupados, entrenamiento)",
        "",
        estab.round(3).rename(columns={"mean": "media", "std": "desv. est."}).to_markdown(),
        "",
        "## Ponderar la clase minoritaria (mejor resultado CV por `scale_pos_weight`)",
        "",
        pond.round(4).to_markdown(),
        "",
        "## Desempeño por año y región (prueba)",
        "",
        sub.round(3).to_markdown(index=False),
        "",
        "## Calibración y matriz de confusión",
        "",
        "![](02_calibracion%s.png) ![](03_matriz_confusion%s.png)" % (sufijo, sufijo),
        "",
        "## Hiperparámetros elegidos",
        "",
        "```json",
        json.dumps(params, indent=2),
        "```",
    ]
    (SAL / f"resultados_xgboost{sufijo}.md").write_text("\n".join(md), encoding="utf-8")
    print(tabla.round(4).to_string())
    print(estab.round(4).to_string())
    print(pond.round(4).to_string())
    print(sub.round(3).to_string(index=False))
    print(f"Listo en {minutos:.1f} min -> {SAL}")


if __name__ == "__main__":
    main()
