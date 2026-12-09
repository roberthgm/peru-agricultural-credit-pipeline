"""Fase 7 · Limpieza profunda + muestra estratificada de 50,000 productores.

Entrada: data/processed/modelo_credito.parquet (217,535 productores, 35 predictores)

1. Limpieza (reglas aplicadas en orden; cada una cuenta los registros que elimina):
   L1  Edad < 18 o > 100 años                         (no plausible para quien conduce la finca)
   L2  Experiencia > edad − 10                         (actividad independiente antes de los 10 años)
   L3  Superficie total faltante                       (variable clave sin dato)
   L4  Superficie total > 500 ha                       (atípico para pequeños/medianos; tierras comunales o error)
   L5  Superficie cosechada > 3 × superficie total     (incoherente aun con dos campañas)
   L6  Sin cultivos cosechados ni animales             (sin producción agropecuaria en el periodo)
   L7  ≥ 3 predictores faltantes                       (capítulos completos sin responder)
   T1  % cultivos con riego = 0 si no tiene cultivos   (faltante estructural, no real)
   L8  Cualquier faltante restante                     (dataset completo, sin imputación)

2. Muestra estratificada de ≤ 50,000:
   - Estratos = año × región natural; asignación proporcional al tamaño del estrato limpio.
   - Se muestrean CONGLOMERADOS completos (GRUPO_CV) al azar dentro de cada estrato, para que la
     validación agrupada siga siendo válida.
   - FACTOR_EXP_MUESTRA = FACTOR_EXP × (productores del estrato / productores muestreados): la muestra
     sigue representando a la población.

3. Partición fija entrenamiento / prueba (80/20) con StratifiedGroupKFold por conglomerado (columna CONJUNTO).
   Todo lo posterior (selección de variables, ajuste) usa solo "entrenamiento".

Salidas
  data/processed/modelo_credito_50k.parquet
  reports/limpieza/resumen_limpieza.md (+ CSV de reglas y comparación muestra vs población)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "data" / "processed" / "modelo_credito.parquet"
SALIDA = RAIZ / "data" / "processed" / "modelo_credito_50k.parquet"
DICC = RAIZ / "docs" / "variables_modelo_credito.csv"
REP = RAIZ / "reports" / "limpieza"
TAMANO = 50_000
SEMILLA = 42


def limpiar(d: pd.DataFrame, predictores: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    registro = []

    def aplicar(codigo: str, regla: str, quitar: pd.Series) -> None:
        nonlocal d
        n0, c0 = len(d), int(d.ACCESO_CREDITO.sum())
        d = d[~quitar.fillna(False)]
        registro.append({"codigo": codigo, "regla": regla, "eliminados": n0 - len(d),
                         "eliminados_con_credito": c0 - int(d.ACCESO_CREDITO.sum()), "quedan": len(d)})

    registro.append({"codigo": "—", "regla": "Dataset de modelado inicial", "eliminados": 0,
                     "eliminados_con_credito": 0, "quedan": len(d)})
    aplicar("L1", "Edad < 18 o > 100 años", (d.EDAD < 18) | (d.EDAD > 100))
    aplicar("L2", "Experiencia > edad − 10", d.EXPERIENCIA > d.EDAD - 10)
    aplicar("L3", "Superficie total faltante", d.SUP_TOTAL_HA.isna())
    aplicar("L4", "Superficie total > 500 ha", d.SUP_TOTAL_HA > 500)
    aplicar("L5", "Superficie cosechada > 3 × superficie total", d.SUP_COSECHADA_HA > 3 * d.SUP_TOTAL_HA)
    aplicar("L6", "Sin cultivos cosechados ni animales", (d.N_CULTIVOS == 0) & (d.TIENE_PECUARIO == 0))
    aplicar("L7", "3 o más predictores faltantes", d[predictores].isna().sum(axis=1) >= 3)

    d = d.copy()
    n_t1 = int((d.PCT_CULTIVOS_RIEGO.isna() & (d.N_CULTIVOS == 0)).sum())
    d.loc[d.N_CULTIVOS == 0, "PCT_CULTIVOS_RIEGO"] = d.loc[d.N_CULTIVOS == 0, "PCT_CULTIVOS_RIEGO"].fillna(0.0)
    registro.append({"codigo": "T1", "regla": f"% cultivos con riego = 0 si no tiene cultivos ({n_t1:,} valores)",
                     "eliminados": 0, "eliminados_con_credito": 0, "quedan": len(d)})
    aplicar("L8", "Cualquier faltante restante (dataset completo)", d[predictores].isna().any(axis=1))
    return d.reset_index(drop=True), pd.DataFrame(registro)


def muestrear(d: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEMILLA)
    d = d.copy()
    # estrato del conglomerado = año × región más frecuente del conglomerado
    est = d.groupby("GRUPO_CV").agg(ANIO=("ANIO", "first"), REGION=("REGION", lambda s: s.mode().iat[0]), n=("ANIO", "size"))
    est["ESTRATO"] = est.ANIO.astype(str) + "-" + est.REGION.astype(str)
    d["ESTRATO"] = d.GRUPO_CV.map(est.ESTRATO)
    N = d.groupby("ESTRATO").size()
    objetivo = np.floor(TAMANO * N / N.sum()).astype(int)

    elegidos = []
    for e, g in est.groupby("ESTRATO"):
        orden = g.sample(frac=1, random_state=int(rng.integers(1e9)))
        acum = orden.n.cumsum()
        elegidos += orden.index[acum <= objetivo[e]].tolist()
    m = d[d.GRUPO_CV.isin(elegidos)].copy()
    n = m.groupby("ESTRATO").size()
    m["FACTOR_EXP_MUESTRA"] = m.FACTOR_EXP * m.ESTRATO.map(d.groupby("ESTRATO").FACTOR_EXP.sum() / m.groupby("ESTRATO").FACTOR_EXP.sum())
    assert len(m) <= TAMANO
    return m.reset_index(drop=True), N, n


def particion(m: pd.DataFrame) -> pd.DataFrame:
    sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEMILLA)
    _, prueba = next(sgkf.split(m, m.ACCESO_CREDITO, groups=m.GRUPO_CV))
    m["CONJUNTO"] = "entrenamiento"
    m.loc[prueba, "CONJUNTO"] = "prueba"
    assert not set(m.loc[m.CONJUNTO == "prueba", "GRUPO_CV"]) & set(m.loc[m.CONJUNTO == "entrenamiento", "GRUPO_CV"])
    return m


def comparar(pob: pd.DataFrame, m: pd.DataFrame) -> pd.DataFrame:
    def resumen(x: pd.DataFrame, w: str) -> dict:
        r = {"n": len(x), "% con crédito (muestra)": 100 * x.ACCESO_CREDITO.mean(),
             "% con crédito (ponderado)": 100 * np.average(x.ACCESO_CREDITO, weights=x[w])}
        for k, v in {1: "Costa", 2: "Sierra", 3: "Selva"}.items():
            r[f"% {v}"] = 100 * (x.REGION == k).mean()
        for c in ["EDAD", "EDUCACION", "SUP_TOTAL_HA", "TAM_HOGAR"]:
            r[f"media {c}"] = x[c].mean()
        for c in ["SEXO_MUJER", "ASOCIADO", "ASISTENCIA_TECNICA", "VENDE_CULTIVOS"]:
            r[f"% {c}"] = 100 * x[c].mean()
        return r
    return pd.DataFrame({"Población limpia": resumen(pob, "FACTOR_EXP"),
                         "Muestra 50k": resumen(m, "FACTOR_EXP_MUESTRA"),
                         "  entrenamiento": resumen(m[m.CONJUNTO == "entrenamiento"], "FACTOR_EXP_MUESTRA"),
                         "  prueba": resumen(m[m.CONJUNTO == "prueba"], "FACTOR_EXP_MUESTRA")})


def main() -> None:
    REP.mkdir(parents=True, exist_ok=True)
    dicc = pd.read_csv(DICC)
    predictores = dicc[~dicc.tipo.isin(["id", "peso", "objetivo"])].variable.tolist()
    d = pd.read_parquet(ENTRADA)

    limpio, registro = limpiar(d, predictores)
    m, N, n = muestrear(limpio)
    m = particion(m)
    m.to_parquet(SALIDA, index=False)

    registro.to_csv(REP / "reglas_limpieza.csv", index=False)
    comp = comparar(limpio, m)
    comp.round(2).to_csv(REP / "muestra_vs_poblacion.csv")
    anio = pd.DataFrame({"limpio": limpio.groupby("ANIO").size(), "muestra": m.groupby("ANIO").size(),
                         "% con crédito muestra": m.groupby("ANIO").ACCESO_CREDITO.mean().mul(100).round(1)})

    md = [
        "# Limpieza profunda y muestra estratificada",
        "",
        "## Reglas de limpieza (en orden)",
        "",
        registro.to_markdown(index=False),
        "",
        f"**Dataset limpio:** {len(limpio):,} productores ({len(d) - len(limpio):,} eliminados, "
        f"{100 * (len(d) - len(limpio)) / len(d):.1f} %) · sin faltantes en los {len(predictores)} predictores.",
        "",
        "## Muestra estratificada",
        "",
        f"- Estratos año × región: {len(N)} · conglomerados muestreados: {m.GRUPO_CV.nunique():,}",
        f"- **Muestra: {len(m):,} productores** · con crédito: {int(m.ACCESO_CREDITO.sum()):,} ({100 * m.ACCESO_CREDITO.mean():.1f} %)",
        f"- Entrenamiento: {int((m.CONJUNTO == 'entrenamiento').sum()):,} · prueba: {int((m.CONJUNTO == 'prueba').sum()):,} "
        f"(conglomerados sin solapamiento)",
        "",
        anio.to_markdown(),
        "",
        "## ¿La muestra representa a la población limpia?",
        "",
        comp.round(2).to_markdown(),
    ]
    (REP / "resumen_limpieza.md").write_text("\n".join(md), encoding="utf-8")
    print(registro.to_string(index=False))
    print(f"\nLimpio: {len(limpio):,} · Muestra: {len(m):,} ({m.GRUPO_CV.nunique():,} conglomerados)")
    print(anio.to_string())
    print(comp.round(2).to_string())


if __name__ == "__main__":
    main()
