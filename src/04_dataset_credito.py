"""Fase 3 · Dataset de modelado: ACCESO A CRÉDITO del productor agropecuario.

Variable objetivo
  ACCESO_CREDITO = 1  si solicitó crédito en los últimos 12 meses y lo obtuvo (P901 = 1 y P902 = 1)
                 = 0  si no solicitó (P901 = 2) o lo solicitó y no lo obtuvo (P902 = 2)

Años: 2016, 2017, 2019, 2022, 2023, 2024, 2025
  - 2021 no tiene el capítulo 900 (cuestionario COVID).
  - 2014, 2015 y 2018 no tienen superficie en hectáreas, experiencia ni nº de parcelas.

Población: pequeños y medianos productores (CODIGO = 1), RESFIN = 1 (encuesta completa) y P901 respondida.
  Los grandes productores/empresas (CODIGO = 2) no están en la muestra 2022–2023 y son otra población.

Fuga de información: se excluye TODO el capítulo 900 (fuente, uso del crédito) y P805_5
(la asociación le dio acceso a crédito). Los montos en soles se pasan a sí/no (inflación).

Salidas
  final.modelo_credito                       tabla en data/ena.duckdb
  data/processed/modelo_credito.parquet      para Python
  docs/variables_modelo_credito.csv          diccionario de las variables elegidas
"""

from __future__ import annotations

import csv
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
DB = RAIZ / "data" / "ena.duckdb"
SALIDA = RAIZ / "data" / "processed" / "modelo_credito.parquet"
DICC = RAIZ / "docs" / "variables_modelo_credito.csv"
ANIOS = (2016, 2017, 2019, 2022, 2023, 2024, 2025)


def si_no(col: str) -> str:
    """1 = Sí, 2 = No -> 1/0; otros códigos -> NULL."""
    return f"CASE WHEN p.{col} = 1 THEN 1 WHEN p.{col} = 2 THEN 0 END"


def gasto(col: str) -> str:
    return f"CASE WHEN p.{col} > 0 THEN 1 WHEN p.{col} = 0 THEN 0 END"


# (nombre, expresión SQL, tipo, grupo, descripción, fuente)
VARIABLES = [
    # ── Identificación y diseño (no son predictores) ──
    ("ANIO", "p.ANIO", "id", "diseño", "Año de la encuesta", "ANIO"),
    ("K_PROD", "p.K_PROD", "id", "diseño", "Llave del productor dentro del año", "derivada"),
    ("GRUPO_CV", "CASE WHEN p.ANIO < 2023 THEN 'C' || p.CONGLOMERADO ELSE 'S' || p.NSEGM END", "id", "diseño",
     "Conglomerado/segmento: grupo para validación cruzada agrupada", "CONGLOMERADO / NSEGM"),
    ("FACTOR_EXP", "p.FACTOR_EXP", "peso", "diseño", "Factor de expansión del productor", "FACTOR / FACTOR_PRODUCTOR"),
    ("DISENO", "p.DISENO", "id", "diseño", "Diseño muestral (conglomerados ≤2022, marco de áreas ≥2023)", "derivada"),
    # ── Objetivo ──
    ("ACCESO_CREDITO",
     "CASE WHEN p.P901 = 1 AND p.P902 = 1 THEN 1 WHEN p.P901 = 2 OR (p.P901 = 1 AND p.P902 = 2) THEN 0 END",
     "objetivo", "objetivo", "Solicitó y obtuvo crédito en los últimos 12 meses", "P901, P902"),
    # ── A. Productor ──
    ("EDAD", "h.EDAD", "numérica", "productor", "Edad del productor (años)", "P1104_A (P1102 = productor)"),
    ("SEXO_MUJER", "h.SEXO_MUJER", "binaria", "productor", "Productora mujer", "P1103 (P1102 = productor)"),
    ("EDUCACION", "h.EDUCACION", "ordinal", "productor", "Nivel educativo 1=sin nivel … 10=superior univ. completa", "P1105 (P1102 = productor)"),
    ("LENGUA_NATIVA", "h.LENGUA_NATIVA", "binaria", "productor", "Lengua materna quechua, aymara u otra nativa", "P1106 (P1102 = productor)"),
    ("EXPERIENCIA", "p.P101", "numérica", "productor", "Años dedicado a la actividad agropecuaria", "P101"),
    # ── B. Hogar ──
    ("TAM_HOGAR", "p.N_CAP1100", "numérica", "hogar", "Nº de miembros del hogar del productor", "cap. 1100 (conteo)"),
    ("VIVE_EN_PARCELA", si_no("P1110"), "binaria", "hogar", "Vive en alguna de sus parcelas", "P1110"),
    # ── C. Tierra y escala ──
    ("SUP_TOTAL_HA", "p.P104_SUP_ha", "numérica", "tierra", "Superficie total de sus parcelas (ha)", "P104_SUP_ha"),
    ("N_PARCELAS", "p.P103", "numérica", "tierra", "Nº de parcelas trabajadas en el distrito (cambia de definición en 2023)", "P103"),
    ("SUP_COSECHADA_HA", "c.SUP_COSECHADA_HA", "numérica", "tierra", "Superficie cosechada total (ha)", "P217_SUP_ha (suma por cultivo)"),
    ("N_CULTIVOS", "p.N_CAP200AB", "numérica", "tierra", "Nº de cultivos cosechados", "cap. 200AB (conteo)"),
    ("ARRIENDA_TIERRA", gasto("P1001A_1"), "binaria", "tierra", "Pagó arrendamiento de tierras", "P1001A_1 > 0"),
    # ── D. Tecnología y riego ──
    ("PCT_CULTIVOS_RIEGO", "c.PCT_CULTIVOS_RIEGO", "numérica", "tecnología", "% de cultivos con riego (no secano)", "P212 por cultivo"),
    ("RIEGO_TECNIFICADO", "c.RIEGO_TECNIFICADO", "binaria", "tecnología", "Algún cultivo con riego tecnificado (goteo, aspersión, etc.)", "P213 en 1–6"),
    ("PAGA_AGUA_RIEGO", gasto("P1001A_3"), "binaria", "tecnología", "Pagó por agua de riego", "P1001A_3 > 0"),
    ("USA_ABONOS", si_no("P301A_13"), "binaria", "tecnología", "Usa abonos", "P301A_13"),
    ("USA_FERTILIZANTES", si_no("P301A_14"), "binaria", "tecnología", "Usa fertilizantes", "P301A_14"),
    ("USA_PLAGUICIDAS", si_no("P301A_15"), "binaria", "tecnología", "Usa plaguicidas", "P301A_15"),
    ("ANALISIS_SUELO", si_no("P301A_1"), "binaria", "tecnología", "Realiza análisis de suelo", "P301A_1"),
    # ── E. Mercado ──
    ("VENDE_CULTIVOS", "c.VENDE_CULTIVOS", "binaria", "mercado", "Vendió parte de su producción agrícola", "P220_1_CANT_1 > 0"),
    ("PCT_CULTIVOS_VENDIDOS", "c.PCT_CULTIVOS_VENDIDOS", "numérica", "mercado", "% de cultivos de los que vendió algo", "P220_1_CANT_1 por cultivo"),
    ("VENDE_AGROIND_EXTERIOR", "c.VENDE_AGROIND_EXTERIOR", "binaria", "mercado", "Vendió a agroindustria o mercado exterior", "P223_3, P223_4"),
    ("VENDE_LIMA_REGIONAL", "c.VENDE_LIMA_REGIONAL", "binaria", "mercado", "Vendió a mercados regionales o de Lima", "P223_2, P223_5"),
    ("CERTIFICACION", si_no("P608"), "binaria", "mercado", "Productos con certificación de calidad", "P608"),
    # ── F. Pecuario ──
    ("TIENE_PECUARIO", "COALESCE(a.TIENE_PECUARIO, 0)", "binaria", "pecuario",
     "Tuvo animales en los últimos 12 meses", "P402A/P404A > 0 (cap. 400A_1)"),
    ("N_ESPECIES_PECUARIAS", "COALESCE(a.N_ESPECIES_PECUARIAS, 0)", "numérica", "pecuario",
     "Nº de especies pecuarias que tuvo (vacunos, ovinos, cuyes, aves…)", "P401A con P402A/P404A > 0"),
    # ── G. Capital social y servicios ──
    ("ASOCIADO", si_no("P801"), "binaria", "servicios", "Pertenece a asociación, cooperativa o comité", "P801"),
    ("COMISION_REGANTES", si_no("P810"), "binaria", "servicios", "Usuario de comisión/junta de regantes", "P810"),
    ("CAPACITACION", si_no("P701"), "binaria", "servicios", "Recibió capacitación (últimos 3 años)", "P701"),
    ("ASISTENCIA_TECNICA", si_no("P704"), "binaria", "servicios", "Recibió asistencia técnica (últimos 3 años)", "P704"),
    ("PAGA_ASISTENCIA_TEC", gasto("P1001A_4"), "binaria", "servicios", "Pagó por asistencia técnica agrícola", "P1001A_4 > 0"),
    ("USA_INFO_PRECIOS", si_no("P707_1"), "binaria", "servicios", "Usó información de precios de venta", "P707_1"),
    # ── H. Contexto ──
    ("REGION", "p.REGION::INT", "categórica", "contexto", "Región natural 1=Costa 2=Sierra 3=Selva", "REGION"),
    ("DEPARTAMENTO", "p.CCDD", "categórica", "contexto", "Código de departamento", "CCDD"),
    ("MINERIA_CERCA", si_no("P603"), "binaria", "contexto", "Minas en explotación cerca de sus cultivos/animales", "P603"),
]


def main() -> None:
    con = duckdb.connect(str(DB))
    con.execute("SET memory_limit = '8GB'")
    con.execute("SET threads = 4")
    con.execute(f"SET temp_directory = '{RAIZ / 'data' / 'tmp_duckdb'}'")
    anios = ", ".join(map(str, ANIOS))

    # Características del productor (fila del hogar con parentesco = productor/a)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE hogar AS
        SELECT ANIO::INT AS ANIO, K_PROD,
               min(TRY_CAST(P1104_A AS DOUBLE))                                AS EDAD,
               max(CASE WHEN P1103 = 2 THEN 1 WHEN P1103 = 1 THEN 0 END)       AS SEXO_MUJER,
               max(CASE WHEN P1105 BETWEEN 1 AND 10 THEN P1105 END)            AS EDUCACION,
               max(CASE WHEN P1106 IN (1, 2, 3) THEN 1 WHEN P1106 IN (4, 5, 6) THEN 0 END) AS LENGUA_NATIVA
        FROM stg.apilada_2014_2025
        WHERE ANIO IN ({anios}) AND P1102 = 1
        GROUP BY ALL
    """)

    # Cultivos: una fila por cultivo cosechado (P205_N), resumida por productor
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE cultivos AS
        SELECT ANIO::INT AS ANIO, K_PROD,
               sum(P217_SUP_ha)                                                         AS SUP_COSECHADA_HA,
               avg(CASE WHEN P212 BETWEEN 2 AND 7 THEN 1.0 WHEN P212 = 1 THEN 0.0 END)  AS PCT_CULTIVOS_RIEGO,
               max(CASE WHEN P213 BETWEEN 1 AND 6 THEN 1 ELSE 0 END)                    AS RIEGO_TECNIFICADO,
               max(CASE WHEN TRY_CAST(P220_1_CANT_1 AS DOUBLE) > 0 THEN 1 ELSE 0 END)   AS VENDE_CULTIVOS,
               avg(CASE WHEN TRY_CAST(P220_1_CANT_1 AS DOUBLE) > 0 THEN 1.0 ELSE 0.0 END) AS PCT_CULTIVOS_VENDIDOS,
               max(CASE WHEN P223_3 = 1 OR P223_4 = 1 THEN 1 ELSE 0 END)                AS VENDE_AGROIND_EXTERIOR,
               max(CASE WHEN P223_2 = 1 OR P223_5 = 1 THEN 1 ELSE 0 END)                AS VENDE_LIMA_REGIONAL
        FROM stg.apilada_2014_2025
        WHERE ANIO IN ({anios}) AND P205_N IS NOT NULL
        GROUP BY ALL
    """)

    # Pecuario: una fila por especie (P401A) aunque no la tenga; cuenta solo las que tuvo
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE animales AS
        SELECT ANIO::INT AS ANIO, K_PROD,
               max(CASE WHEN TRY_CAST(P402A AS DOUBLE) > 0 OR TRY_CAST(P404A AS DOUBLE) > 0 THEN 1 ELSE 0 END) AS TIENE_PECUARIO,
               count(DISTINCT CASE WHEN TRY_CAST(P402A AS DOUBLE) > 0 OR TRY_CAST(P404A AS DOUBLE) > 0 THEN P401A END) AS N_ESPECIES_PECUARIAS
        FROM stg.apilada_2014_2025
        WHERE ANIO IN ({anios}) AND P401A IS NOT NULL
        GROUP BY ALL
    """)

    # Productores sin cultivos cosechados: variables de cultivo = 0 (no vendió, sin riego), superficie = 0
    sel = []
    for nombre, expr, *_ in VARIABLES:
        if expr.startswith("c.") and nombre != "PCT_CULTIVOS_RIEGO":
            expr = f"COALESCE({expr}, 0)"
        sel.append(f"{expr} AS {nombre}")

    con.execute(f"""
        CREATE OR REPLACE TABLE final.modelo_credito AS
        SELECT {', '.join(sel)}
        FROM final.productor_anio p
        LEFT JOIN hogar h USING (ANIO, K_PROD)
        LEFT JOIN cultivos c USING (ANIO, K_PROD)
        LEFT JOIN animales a USING (ANIO, K_PROD)
        WHERE p.ANIO IN ({anios}) AND p.RESFIN = 1 AND p.P901 IS NOT NULL AND p.CODIGO = 1
        ORDER BY ANIO, K_PROD
    """)

    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"COPY final.modelo_credito TO '{SALIDA}' (FORMAT parquet, COMPRESSION zstd)")

    DICC.parent.mkdir(parents=True, exist_ok=True)
    with DICC.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["variable", "tipo", "grupo", "descripcion", "fuente_ena", "pct_faltante"])
        n = con.execute("SELECT count(*) FROM final.modelo_credito").fetchone()[0]
        for nombre, _, tipo, grupo, desc, fuente in VARIABLES:
            falt = con.execute(f"SELECT count(*) - count({nombre}) FROM final.modelo_credito").fetchone()[0]
            w.writerow([nombre, tipo, grupo, desc, fuente, round(100 * falt / n, 1)])

    filas, pos = con.execute("SELECT count(*), sum(ACCESO_CREDITO) FROM final.modelo_credito").fetchone()
    predictores = sum(1 for v in VARIABLES if v[2] not in ("id", "peso", "objetivo"))
    print(f"final.modelo_credito: {filas:,} productores · {pos:,} con crédito ({100 * pos / filas:.1f} %) · {predictores} predictores")
    print(f"-> {SALIDA}\n-> {DICC}")
    con.close()


if __name__ == "__main__":
    main()
