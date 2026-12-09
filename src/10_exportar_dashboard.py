"""Fase 11 · Exporta los resultados agregados que muestra el dashboard.

Genera 4 archivos JSON en data/dashboard/, cada uno {"tablas": {nombre: [filas]}, "meta": [...]}:
  procedimiento.json  línea de tiempo, embudo de registros, reglas de limpieza, decisiones
  datos.json          acceso a crédito por año, grupo y departamento (análisis exploratorio)
  modelo.json         métricas v1/v2, curvas ROC y PR, calibración, matriz de confusión,
                      desempeño por año/región, selección de variables
  shap.json           importancia, efectos en puntos porcentuales, dependencia, departamentos, regiones

Solo contiene agregados: ningún registro individual de productor.
Se escriben en data/dashboard/ (tablero en claude.ai) y en app/datos/ (app Plotly Dash).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

RAIZ = Path(__file__).resolve().parents[1]
SAL = RAIZ / "data" / "dashboard"
SAL_APP = RAIZ / "app" / "datos"
DB = RAIZ / "data" / "ena.duckdb"

DEPARTAMENTOS = {
    "01": "Amazonas", "02": "Áncash", "03": "Apurímac", "04": "Arequipa", "05": "Ayacucho", "06": "Cajamarca",
    "07": "Callao", "08": "Cusco", "09": "Huancavelica", "10": "Huánuco", "11": "Ica", "12": "Junín",
    "13": "La Libertad", "14": "Lambayeque", "15": "Lima", "16": "Loreto", "17": "Madre de Dios",
    "18": "Moquegua", "19": "Pasco", "20": "Piura", "21": "Puno", "22": "San Martín", "23": "Tacna",
    "24": "Tumbes", "25": "Ucayali",
}


def filas(df: pd.DataFrame) -> list[dict]:
    df = df.replace({np.nan: None})
    return json.loads(df.to_json(orient="records", force_ascii=False))


def guardar(nombre: str, tablas: dict[str, pd.DataFrame], entradas: str) -> None:
    codigo = Path(__file__).read_text(encoding="utf-8")
    doc = {"tablas": {k: filas(v) for k, v in tablas.items()},
           "meta": [{"label": "10_exportar_dashboard.py", "value": codigo, "type": "code", "lang": "python"},
                    {"label": "Entradas", "value": entradas}]}
    texto = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    (SAL / nombre).write_text(texto, encoding="utf-8")
    (SAL_APP / nombre).write_text(texto, encoding="utf-8")
    print(f"{nombre}: " + ", ".join(f"{k} ({len(v)})" for k, v in tablas.items()))


# ───────────────────────────── procedimiento ─────────────────────────────
def procedimiento() -> None:
    tl = pd.read_csv(RAIZ / "docs" / "linea_tiempo_datos.csv", dtype={"id": str})
    tl = tl.rename(columns={"decision_o_hallazgo": "hallazgo"})
    for c in ("filas_entrada", "filas_salida"):
        tl[c] = pd.to_numeric(tl[c], errors="coerce")

    con = duckdb.connect(str(DB), read_only=True)
    q = lambda s: con.execute(s).fetchone()[0]
    anios = "(2016,2017,2019,2022,2023,2024,2025)"
    m50 = pd.read_parquet(RAIZ / "data" / "processed" / "modelo_credito_50k.parquet", columns=["CONJUNTO"])
    limpio = pd.read_csv(RAIZ / "reports" / "limpieza" / "reglas_limpieza.csv").quedan.iloc[-1]
    embudo = pd.DataFrame([
        ("hist", "ENA 2014–2024 (archivo SPSS)", q("SELECT count(*) FROM raw.ena_2014_2024"), "Filas originales: una por cultivo, parcela, miembro…"),
        ("ena2025", "ENA 2025 (30 tablas apiladas)", q("SELECT count(*) FROM final.ena_2025_apilada"), "21 módulos del INEI"),
        ("productor_anio", "Productor-año 2014–2025", q("SELECT count(*) FROM final.productor_anio"), "Una fila por productor y año; −45,286 llaves sin cuestionario principal"),
        ("completos", "Encuesta completa", q("SELECT count(*) FROM final.productor_anio WHERE RESFIN = 1"), "RESFIN = 1"),
        ("anios", "Años con datos de crédito y superficie", q(f"SELECT count(*) FROM final.productor_anio WHERE RESFIN = 1 AND ANIO IN {anios}"), "Sin 2014, 2015, 2018 ni 2021"),
        ("p901", "Pregunta de crédito respondida", q(f"SELECT count(*) FROM final.productor_anio WHERE RESFIN = 1 AND ANIO IN {anios} AND P901 IS NOT NULL"), "P901 con respuesta"),
        ("modelado", "Pequeños y medianos productores", q("SELECT count(*) FROM final.modelo_credito"), "CODIGO = 1 · dataset del modelo v1"),
        ("limpio", "Tras la limpieza profunda", int(limpio), "8 reglas; sin faltantes"),
        ("muestra", "Muestra estratificada", len(m50), "Año × región, conglomerados completos · modelo final"),
        ("entrenamiento", "Entrenamiento", int((m50.CONJUNTO == "entrenamiento").sum()), "80 % por conglomerado"),
        ("prueba", "Prueba", int((m50.CONJUNTO == "prueba").sum()), "20 % no visto por el modelo"),
    ], columns=["clave", "paso", "registros", "nota"])
    embudo.insert(0, "orden", range(1, len(embudo) + 1))

    limpieza = pd.read_csv(RAIZ / "reports" / "limpieza" / "reglas_limpieza.csv")

    dec = []
    for linea in (RAIZ / "docs" / "bitacora_procesamiento.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| (D\d\d) \| (.+?) \| (.+?) \| (.+?) \|$", linea)
        if m:
            dec.append(m.groups())
    decisiones = pd.DataFrame(dec, columns=["codigo", "decision", "alternativas", "motivo"])
    decisiones = decisiones.apply(lambda c: c.str.replace("`", "", regex=False))

    guardar("procedimiento.json", {"linea_tiempo": tl, "embudo": embudo, "limpieza": limpieza, "decisiones": decisiones},
            "docs/linea_tiempo_datos.csv, data/ena.duckdb, data/processed/modelo_credito_50k.parquet, "
            "reports/limpieza/reglas_limpieza.csv, docs/bitacora_procesamiento.md")


# ───────────────────────────── datos ─────────────────────────────
def datos() -> None:
    e = RAIZ / "reports" / "eda"
    anio = pd.read_csv(e / "credito_por_anio.csv")
    anio = anio.rename(columns={"con_credito_muestra": "con_credito"}).astype({"ANIO": int, "n_muestra": int, "con_credito": int})
    anio["tasa_credito"] = anio.tasa_credito.round(1)
    anio["productores_expandidos"] = anio.productores_expandidos.round(0).astype(int)
    grupo = pd.read_csv(e / "credito_por_grupo.csv")
    grupo["tasa_credito"] = grupo.tasa_credito.round(1)
    grupo["pct_poblacion"] = grupo.pct_poblacion.round(1)
    grupo["id"] = [f"g{i:02d}" for i in range(len(grupo))]
    dep = pd.read_csv(e / "credito_por_departamento.csv", dtype={"DEPARTAMENTO": str})
    dep["departamento"] = dep.DEPARTAMENTO.map(DEPARTAMENTOS)
    dep = dep.rename(columns={"DEPARTAMENTO": "codigo"}).astype({"n_muestra": int})
    dep["tasa_credito"] = dep.tasa_credito.round(1)
    guardar("datos.json", {"credito_anio": anio, "credito_grupo": grupo, "credito_depto": dep[["codigo", "departamento", "n_muestra", "tasa_credito"]]},
            "reports/eda/credito_por_anio.csv, credito_por_grupo.csv, credito_por_departamento.csv "
            "(dataset de modelado v1, 217,535 productores; tasas ponderadas con FACTOR_EXP)")


# ───────────────────────────── modelo ─────────────────────────────
def modelo() -> None:
    v1 = pd.read_csv(RAIZ / "reports" / "modelo" / "metricas_prueba.csv", index_col=0)
    v2 = pd.read_csv(RAIZ / "reports" / "modelo_v2" / "metricas_prueba.csv", index_col=0)
    hp = json.loads((RAIZ / "reports" / "modelo_v2" / "mejores_hiperparametros.json").read_text())
    hp1 = json.loads((RAIZ / "reports" / "modelo" / "mejores_hiperparametros.json").read_text())
    claves = {"AUC-ROC": "auc_roc", "AUC-PR": "auc_pr", "Balanced accuracy": "bal_acc", "F1 (con crédito)": "f1",
              "Precisión (con crédito)": "precision", "Recall / sensibilidad": "recall", "Especificidad": "especificidad",
              "MCC": "mcc", "Kappa de Cohen": "kappa", "Accuracy": "accuracy", "Brier": "brier", "Log-loss": "logloss"}
    met = pd.DataFrame({
        "clave": [claves[k] for k in v2.index], "metrica": v2.index,
        "v1": v1.iloc[:, 0].round(3).values, "v2": v2.iloc[:, 0].round(3).values,
        "trivial_v2": v2["Referencia trivial (prevalencia)"].round(3).values,
    })

    pred = pd.read_parquet(RAIZ / "data" / "processed" / "predicciones_xgb_credito_v2.parquet")
    y, p, u = pred.y.to_numpy(), pred.p.to_numpy(), hp["umbral_f1_oof"]
    fpr, tpr, thr = roc_curve(y, p)
    idx = np.unique(np.linspace(0, len(fpr) - 1, 150).astype(int))
    roc = pd.DataFrame({"fpr": fpr[idx].round(4), "tpr": tpr[idx].round(4), "umbral": np.clip(thr[idx], 0, 1).round(4)})
    prec, rec, thr2 = precision_recall_curve(y, p)
    idx = np.unique(np.linspace(0, len(rec) - 2, 150).astype(int))
    pr = pd.DataFrame({"recall": rec[idx].round(4), "precision": prec[idx].round(4), "umbral": thr2[idx].round(4)})

    dec = pd.qcut(p, 10, labels=False, duplicates="drop")
    cal = pd.DataFrame({"y": y, "p": p, "decil": dec + 1}).groupby("decil").agg(prob_media=("p", "mean"), observado=("y", "mean"), n=("y", "size")).reset_index()
    cal[["prob_media", "observado"]] = (cal[["prob_media", "observado"]] * 100).round(1)

    yhat = (p >= u).astype(int)
    conf = pd.DataFrame([(r, c, int(((y == r) & (yhat == c)).sum())) for r in (0, 1) for c in (0, 1)], columns=["real", "prediccion", "n"])
    conf["real_txt"] = conf.real.map({0: "Sin crédito", 1: "Con crédito"})
    conf["pred_txt"] = conf.prediccion.map({0: "Sin crédito", 1: "Con crédito"})
    conf["pct_fila"] = (100 * conf.n / conf.groupby("real").n.transform("sum")).round(1)
    conf["clave"] = conf.real.astype(str) + conf.prediccion.astype(str)

    sub = pd.read_csv(RAIZ / "reports" / "modelo_v2" / "metricas_por_anio_region.csv")
    sub.columns = ["grupo", "valor", "n", "prevalencia", "auc_roc", "auc_pr", "bal_acc", "f1", "mcc"]
    sub["prevalencia"] = (sub.prevalencia * 100).round(1)
    sub[["auc_roc", "auc_pr", "bal_acc", "f1", "mcc"]] = sub[["auc_roc", "auc_pr", "bal_acc", "f1", "mcc"]].round(3)
    sub["clave"] = sub.grupo.str.lower() + "_" + sub.valor.astype(str)

    curva = pd.read_csv(RAIZ / "reports" / "seleccion" / "curva_numero_variables.csv")[["k", "auc_pr_cv", "auc_pr_sd", "auc_roc_cv"]].round(4)
    var = pd.read_csv(RAIZ / "docs" / "variables_seleccionadas.csv")[["puesto_shap", "variable", "descripcion", "grupo", "shap_medio_abs", "seleccionada", "motivo"]]
    var["shap_medio_abs"] = var.shap_medio_abs.round(4)

    info = pd.DataFrame([
        ("n_entrenamiento", "Productores en entrenamiento", 39868), ("n_prueba", "Productores en prueba", len(pred)),
        ("con_credito_prueba", "Con crédito en prueba", int(y.sum())), ("umbral", "Umbral de decisión (máx. F1 en CV)", round(u, 3)),
        ("umbral_v1", "Umbral de decisión v1", round(hp1["umbral_f1_oof"], 3)),
        ("cv_auc_pr", "AUC-PR en validación cruzada", round(hp["cv_auc_pr"], 3)), ("cv_auc_pr_sd", "Desv. est. AUC-PR CV", round(hp["cv_auc_pr_sd"], 3)),
        ("n_variables", "Predictores", 18), ("max_depth", "Profundidad máxima", hp["params"]["max_depth"]),
        ("n_estimators", "Número de árboles", hp["params"]["n_estimators"]), ("learning_rate", "Tasa de aprendizaje", round(hp["params"]["learning_rate"], 3)),
        ("minutos_v1", "Minutos de entrenamiento v1", 51), ("minutos_v2", "Minutos de entrenamiento v2", 3.7),
    ], columns=["clave", "concepto", "valor"])

    guardar("modelo.json", {"metricas": met, "modelo_info": info, "curva_roc": roc, "curva_pr": pr, "calibracion": cal,
                            "confusion": conf, "metricas_grupo": sub, "seleccion_curva": curva, "variables": var},
            "reports/modelo/*, reports/modelo_v2/*, data/processed/predicciones_xgb_credito_v2.parquet, "
            "reports/seleccion/curva_numero_variables.csv, docs/variables_seleccionadas.csv")


# ───────────────────────────── SHAP ─────────────────────────────
def shap() -> None:
    s = RAIZ / "reports" / "shap"
    imp = pd.read_csv(s / "importancia_global.csv").rename(columns={"Unnamed: 0": "variable"})
    imp.columns = ["variable", "shap", "etiqueta"]
    imp["shap"] = imp.shap.round(3)
    bin_ = pd.read_csv(s / "efecto_binarias_pp.csv")
    bin_.columns = ["factor", "efecto_pp"]
    bin_["tipo"] = "Práctica o servicio (No → Sí)"
    num = pd.read_csv(s / "efecto_numericas_pp.csv")
    num.columns = ["factor", "efecto_pp"]
    num["tipo"] = "Variable numérica (percentil 25 → 75)"
    efectos = pd.concat([bin_, num]).sort_values("efecto_pp", ascending=False)
    efectos["efecto_pp"] = efectos.efecto_pp.round(1)
    efectos["id"] = [f"e{i:02d}" for i in range(len(efectos))]
    dep = pd.read_csv(s / "efecto_departamento.csv")
    dep.columns = ["departamento", "shap"]
    dep["shap"] = dep.shap.round(2)
    reg = pd.read_csv(s / "importancia_por_region.csv").rename(columns={"Unnamed: 0": "etiqueta"}).round(3)
    reg.columns = ["etiqueta", *reg.columns[1:]]

    sv = pd.read_parquet(RAIZ / "data" / "processed" / "shap_v2_prueba.parquet")
    x = pd.read_parquet(RAIZ / "data" / "processed" / "modelo_credito_50k.parquet")
    x = x[x.CONJUNTO == "prueba"][["ANIO", "K_PROD", "SUP_COSECHADA_HA", "EDAD", "TAM_HOGAR", "EDUCACION", "PCT_CULTIVOS_RIEGO", "PCT_CULTIVOS_VENDIDOS"]]
    j = sv.merge(x, on=["ANIO", "K_PROD"], how="inner")
    assert len(j) == len(sv)
    etq = dict(zip(imp.variable, imp.etiqueta))
    dep_rows = []
    for v in ["SUP_COSECHADA_HA", "EDAD", "TAM_HOGAR", "EDUCACION", "PCT_CULTIVOS_RIEGO", "PCT_CULTIVOS_VENDIDOS"]:
        col = j[v].astype(float)
        if v == "SUP_COSECHADA_HA":
            bins = pd.cut(col, [-0.001, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10, 20, 50, 2000])
        elif col.nunique() > 20:
            bins = pd.qcut(col, 15, duplicates="drop")
        else:
            bins = col
        g = pd.DataFrame({"x": col, "s": j["SHAP_" + v]}).groupby(bins, observed=True).agg(x=("x", "mean"), shap=("s", "mean"), n=("s", "size"))
        g = g[g.n >= 20]
        for _, r in g.iterrows():
            dep_rows.append({"variable": v, "etiqueta": etq[v], "x": round(float(r.x), 3), "shap": round(float(r.shap), 3), "n": int(r.n)})
    depend = pd.DataFrame(dep_rows)
    guardar("shap.json", {"shap_importancia": imp, "shap_efectos": efectos, "shap_depto": dep, "shap_region": reg, "shap_dependencia": depend},
            "reports/shap/*.csv, data/processed/shap_v2_prueba.parquet (conjunto de prueba, 9,969 productores)")


def main() -> None:
    SAL.mkdir(parents=True, exist_ok=True)
    SAL_APP.mkdir(parents=True, exist_ok=True)
    procedimiento()
    datos()
    modelo()
    shap()


if __name__ == "__main__":
    main()
