"""Fase 2 · Une ENA 2014–2024 y ENA 2025 en una base de UNA FILA POR PRODUCTOR Y AÑO.

Entrada (en data/ena.duckdb): raw.ena_2014_2024 (vista Parquet) y final.ena_2025_apilada.

Salida:
  stg.apilada_2014_2025       vista: las dos bases apiladas con la misma estructura
  stg.multivalor              por variable y año: productores con dato y con >1 valor distinto
  ref.clasificacion_variables cada variable: nivel productor o varias filas, y por qué
  ref.anclas_capitulos        columna usada para contar registros de cada capítulo multi-fila
  ref.llaves_excluidas        llaves sin cuestionario principal (no entran en la base)
  final.productor_anio        1 fila por productor-año, 2014–2025
  ref.cobertura_variables     % de productores con dato, por variable y año

Reglas
- Llave del productor (K_PROD):
    2014–2022 (diseño por conglomerados):  'C' || CONGLOMERADO-NSELUA-UA
    2023–2025 (marco de áreas):            'S' || NSEGM-ID_PROD-UA
- Entra un productor si tiene datos del cuestionario principal (P103, P110_1, P701, P1001A_1 o P1100).
  Así se excluyen en 2021 ~40.9 mil llaves de derivados agrícolas (cap. 200C) que no enlazan
  con ningún productor, y en otros años unidades no entrevistadas.
- Variable de nivel productor = viene de una tabla 2025 de una fila por productor,
  o no existe en 2025 y tiene un solo valor por productor en ≥99.5 % de los casos en todos los años.
  Se toma max() (único valor); LATITUD/LONGITUD se promedian.
- Capítulos con varias filas (parcelas, cultivos, animales…): N_<CAPITULO> = nº de registros,
  contando una columna ancla que existe en todos los años.
- FACTOR_EXP = FACTOR (2014–2022) o FACTOR_PRODUCTOR (2023–2025).

Uso:
    python src/03_base_productor_anio.py                 # reutiliza stg.multivalor si existe
    python src/03_base_productor_anio.py --reclasificar  # recalcula stg.multivalor (~30 min)
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import duckdb

RAIZ = Path(__file__).resolve().parents[1]
DB = RAIZ / "data" / "ena.duckdb"

TABLAS_PRODUCTOR_2025 = (
    "caratula", "cap100a_01", "cap100b_01", "cap300ab", "cap500ab",
    "cap600", "cap700", "cap800", "cap900", "cap1000",
)
UMBRAL_MULTIVALOR = 0.005
NUCLEO = ["P103", "P110_1", "P701", "P1001A_1", "P1100"]
PROMEDIAR = {"LATITUD", "LONGITUD"}
# Columnas que no se agregan como variables (se generan aparte o son de la estructura apilada)
EXCLUIR = {"ANIO", "TABLA", "K_PROD", "FACTOR", "FACTOR_PRODUCTOR", "FACTOR_SUPERFICIE"}

# capítulo multi-fila -> (columna ancla, descripción). COUNT(DISTINCT ...) cuando la tabla
# se repite en 2025 (CAP100A_04 y USOSTIERRA son los mismos lotes).
ANCLAS = {
    "CAP100A_02": ("P102C_N", "count", "departamentos donde tiene tierras"),
    "CAP100A_03": ("P108", "count", "parcelas"),
    "LOTES": ("P105 || '-' || P115_LOTE", "distinct", "lotes distintos (parcela-lote); solo 2023–2025"),
    "CAP100B_02": ("P147_SUP_ha", "count", "parcelas trabajadas en 12 meses"),
    # P205_N existe 2014–2025 y en 2025 coincide con las filas de CAP200AB (P217_SUP_ha falta en 2014, 2015 y 2018)
    "CAP200AB": ("P205_N", "count", "cultivos cosechados"),
    "CAP200A": ("P218C_NRO", "count", "cultivos con cortes/cosechas múltiples"),
    "CAP200B_1": ("P224E_7", "count", "cultivos con pérdida total"),
    "CAP200C": ("P229E_1_CANT_ENT", "count", "derivados agrícolas"),
    "CAP200D": ("P229I_2_ENT", "count", "subproductos agrícolas"),
    "CAP200E": ("P236", "count", "registros de costos de cultivo"),
    "CAP400A": ("P401", "count", "especies pecuarias al día de la entrevista"),
    "CAP400A_1": ("P401A", "count", "especies pecuarias en 12 meses"),
    "CAP400A_2": ("P405A", "count", "registros de producción pecuaria (A_2)"),
    "CAP400A_3": ("P410AE", "count", "registros de producción pecuaria (A_3)"),
    "CAP400B": ("P411B", "count", "subproductos pecuarios"),
    "CAP400C": ("P421_3_CANT_ENT", "count", "derivados pecuarios"),
    "CAP1100": ("P1100", "count", "miembros del hogar del productor"),
    "CAP1200A_IS": ("P1204_MES", "count", "cultivos con intención de siembra"),
    "CAP1200B_ME": ("P1208", "count", "maquinaria y equipo"),
}

LLAVE_SQL = (
    "CASE WHEN ANIO < 2023 THEN 'C' || CONGLOMERADO || '-' || NSELUA || '-' || UA "
    "ELSE 'S' || NSEGM || '-' || ID_PROD || '-' || UA END"
)


def q(c: str) -> str:
    return '"' + c.replace('"', '""') + '"'


def conectar() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(str(DB))
    con.execute("SET memory_limit = '8GB'")
    con.execute("SET threads = 4")
    con.execute("SET preserve_insertion_order = false")
    con.execute(f"SET temp_directory = '{RAIZ / 'data' / 'tmp_duckdb'}'")
    con.execute("SET enable_progress_bar = false")
    for s in ("stg", "ref", "final"):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {s}")
    return con


def vista_apilada(con) -> None:
    hist = [r[0] for r in con.execute("DESCRIBE raw.ena_2014_2024").fetchall()]
    # En 2025 ESTRATO y P229D_UM_COD son códigos con cero inicial -> texto en ambas bases
    sel = ", ".join(
        f"CAST({q(c)} AS VARCHAR) AS {q(c)}" if c in ("ESTRATO", "P229D_UM_COD") else q(c) for c in hist
    )
    con.execute(f"""
        CREATE OR REPLACE VIEW stg.apilada_2014_2025 AS
        SELECT {LLAVE_SQL} AS K_PROD, * FROM (
            SELECT NULL::VARCHAR AS TABLA, {sel} FROM raw.ena_2014_2024
            UNION ALL BY NAME
            SELECT * FROM final.ena_2025_apilada
        )
    """)


def anios(con) -> list[int]:
    return [int(r[0]) for r in con.execute(
        "SELECT DISTINCT ANIO FROM raw.ena_2014_2024 UNION SELECT DISTINCT ANIO FROM final.ena_2025_apilada ORDER BY 1"
    ).fetchall()]


def calcular_multivalor(con) -> None:
    """Por variable y año: productores con dato y productores con más de un valor distinto."""
    cols = [r[0] for r in con.execute("DESCRIBE stg.apilada_2014_2025").fetchall() if r[0] not in ("ANIO", "TABLA", "K_PROD")]
    con.execute("CREATE OR REPLACE TABLE stg.multivalor (anio INT, variable VARCHAR, prod_con_dato BIGINT, prod_multivalor BIGINT)")
    t0, bloque = time.time(), 120
    for a in anios(con):
        con.execute(f"CREATE OR REPLACE TEMP TABLE _y AS SELECT * FROM stg.apilada_2014_2025 WHERE ANIO = {a} AND K_PROD IS NOT NULL")
        for i in range(0, len(cols), bloque):
            parte = cols[i:i + bloque]
            aggs = ", ".join(f"count({q(x)}) > 0 AS d{j}, min({q(x)}) IS DISTINCT FROM max({q(x)}) AS m{j}" for j, x in enumerate(parte))
            sums = ", ".join(f"sum(d{j}::INT), sum(m{j}::INT)" for j in range(len(parte)))
            r = con.execute(f"SELECT {sums} FROM (SELECT {aggs} FROM _y GROUP BY K_PROD)").fetchone()
            con.executemany("INSERT INTO stg.multivalor VALUES (?, ?, ?, ?)",
                            [(a, x, r[2 * j], r[2 * j + 1]) for j, x in enumerate(parte)])
        print(f"  multivalor {a}: {(time.time() - t0) / 60:.1f} min", flush=True)


def clasificar(con) -> list[str]:
    con.execute(f"""
        CREATE OR REPLACE TABLE ref.clasificacion_variables AS
        WITH t AS (
            SELECT variable,
                   bool_or(tabla IN {TABLAS_PRODUCTOR_2025})  AS en_tabla_productor_2025,
                   bool_and(tabla IN {TABLAS_PRODUCTOR_2025}) AS solo_tabla_productor_2025,
                   string_agg(DISTINCT tabla, ',')            AS tablas_2025
            FROM ref.tipos_2025 GROUP BY 1
        ), m AS (
            SELECT variable,
                   sum(prod_con_dato) AS prod_con_dato,
                   max(prod_multivalor::DOUBLE / nullif(prod_con_dato, 0)) AS peor_tasa_multivalor,
                   string_agg(anio::VARCHAR, ',' ORDER BY anio) FILTER (WHERE prod_con_dato > 0) AS anios_con_dato
            FROM stg.multivalor GROUP BY 1
        )
        SELECT m.variable, t.tablas_2025, m.anios_con_dato, m.prod_con_dato,
               round(m.peor_tasa_multivalor, 4) AS peor_tasa_multivalor,
               CASE
                 WHEN m.prod_con_dato = 0 THEN 'sin datos'
                 WHEN t.solo_tabla_productor_2025 THEN 'productor'
                 WHEN t.variable IS NULL AND m.peor_tasa_multivalor <= {UMBRAL_MULTIVALOR} THEN 'productor'
                 WHEN t.en_tabla_productor_2025 AND m.peor_tasa_multivalor <= {UMBRAL_MULTIVALOR} THEN 'productor'
                 ELSE 'varias filas'
               END AS nivel,
               CASE
                 WHEN m.prod_con_dato = 0 THEN 'sin datos en ningún año'
                 WHEN t.solo_tabla_productor_2025 THEN 'tabla 2025 de una fila por productor'
                 WHEN t.variable IS NULL AND m.peor_tasa_multivalor <= {UMBRAL_MULTIVALOR} THEN 'solo 2014–2024; un valor por productor'
                 WHEN t.en_tabla_productor_2025 AND m.peor_tasa_multivalor <= {UMBRAL_MULTIVALOR} THEN 'en varias tablas 2025; un valor por productor'
                 ELSE 'varios valores por productor (cultivo, parcela, animal…)'
               END AS motivo
        FROM m LEFT JOIN t USING (variable)
        ORDER BY variable
    """)
    vars_prod = [r[0] for r in con.execute(
        "SELECT variable FROM ref.clasificacion_variables WHERE nivel = 'productor' ORDER BY variable"
    ).fetchall()]
    return [v for v in vars_prod if v not in EXCLUIR]


def construir(con, vars_prod: list[str]) -> None:
    nucleo = " OR ".join(f"{q(c)} IS NOT NULL" for c in NUCLEO)
    # Llaves excluidas (para documentar)
    con.execute(f"""
        CREATE OR REPLACE TABLE ref.llaves_excluidas AS
        SELECT ANIO, K_PROD, count(*) AS filas, max(RESFIN) AS resfin,
               CASE WHEN K_PROD IS NULL THEN 'llave incompleta' ELSE 'sin cuestionario principal' END AS motivo
        FROM stg.apilada_2014_2025
        GROUP BY ANIO, K_PROD
        HAVING K_PROD IS NULL OR NOT bool_or({nucleo})
    """)

    con.execute("CREATE OR REPLACE TABLE ref.anclas_capitulos (capitulo VARCHAR, columna_ancla VARCHAR, conteo VARCHAR, descripcion VARCHAR)")
    con.executemany("INSERT INTO ref.anclas_capitulos VALUES (?, ?, ?, ?)",
                    [(k, a, m, d) for k, (a, m, d) in ANCLAS.items()])

    sel = [
        "ANIO::INT AS ANIO",
        "K_PROD",
        "CASE WHEN ANIO < 2023 THEN 'conglomerados' ELSE 'marco de areas' END AS DISENO",
        "max(CASE WHEN ANIO < 2023 THEN FACTOR ELSE FACTOR_PRODUCTOR END) AS FACTOR_EXP",
        "count(*) AS N_FILAS_ORIGEN",
    ]
    for v in vars_prod:
        sel.append(f"{'avg' if v in PROMEDIAR else 'max'}({q(v)}) AS {q(v)}")
    for cap, (ancla, modo, _) in ANCLAS.items():
        expr = f"count(DISTINCT {ancla})" if modo == "distinct" else f"count({q(ancla)})"
        sel.append(f"{expr} AS N_{cap}")

    con.execute(f"""
        CREATE OR REPLACE TABLE final.productor_anio AS
        SELECT {', '.join(sel)} FROM stg.apilada_2014_2025 WHERE FALSE GROUP BY ANIO, K_PROD
    """)
    t0 = time.time()
    for a in anios(con):
        con.execute(f"""
            INSERT INTO final.productor_anio
            SELECT {', '.join(sel)}
            FROM stg.apilada_2014_2025
            WHERE ANIO = {a} AND K_PROD IS NOT NULL
            GROUP BY ANIO, K_PROD
            HAVING bool_or({nucleo})
        """)
        print(f"  productor_anio {a}: {(time.time() - t0) / 60:.1f} min", flush=True)

    # Si un capítulo no existe en un año (ancla sin datos), el conteo es NULL y no 0:
    # "no se preguntó" no es lo mismo que "tiene cero registros".
    for cap in ANCLAS:
        con.execute(f"""
            UPDATE final.productor_anio SET N_{cap} = NULL
            WHERE ANIO IN (SELECT ANIO FROM final.productor_anio GROUP BY ANIO HAVING sum(N_{cap}) = 0)
        """)


def cobertura(con) -> None:
    cols = [r[0] for r in con.execute("DESCRIBE final.productor_anio").fetchall()
            if r[0] not in ("ANIO", "K_PROD", "DISENO")]
    con.execute("CREATE OR REPLACE TABLE ref.cobertura_variables (variable VARCHAR, anio INT, productores BIGINT, con_dato BIGINT, pct DOUBLE)")
    for a in anios(con):
        r = con.execute(
            f"SELECT count(*), {', '.join(f'count({q(c)})' for c in cols)} FROM final.productor_anio WHERE ANIO = {a}"
        ).fetchone()
        n = r[0]
        con.executemany("INSERT INTO ref.cobertura_variables VALUES (?, ?, ?, ?, ?)",
                        [(c, a, n, r[i + 1], round(100 * r[i + 1] / n, 1) if n else None) for i, c in enumerate(cols)])
    # versión ancha: una columna por año, más fácil de leer
    lista = ", ".join(f"'{a}'" for a in anios(con))
    con.execute(f"""
        CREATE OR REPLACE TABLE ref.cobertura_variables_ancha AS
        WITH p AS (PIVOT (SELECT variable, anio::VARCHAR AS anio, pct FROM ref.cobertura_variables)
                   ON anio IN ({lista}) USING first(pct))
        SELECT p.*, v.etiqueta,
               (SELECT count(*) FROM ref.cobertura_variables c WHERE c.variable = p.variable AND c.pct > 0) AS anios_con_dato
        FROM p LEFT JOIN ref.variables_2014_2024 v USING (variable)
        ORDER BY anios_con_dato DESC, variable
    """)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--reclasificar", action="store_true")
    args = ap.parse_args()
    t0 = time.time()
    con = conectar()
    vista_apilada(con)
    existe = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_schema='stg' AND table_name='multivalor'"
    ).fetchone()[0]
    if args.reclasificar or not existe:
        print("Calculando multivalor por variable y año…")
        calcular_multivalor(con)
    vars_prod = clasificar(con)
    print(f"Variables de nivel productor: {len(vars_prod)}")
    construir(con, vars_prod)
    cobertura(con)
    f, c = con.execute("SELECT count(*), (SELECT count(*) FROM (DESCRIBE final.productor_anio)) FROM final.productor_anio").fetchone()
    print(f"final.productor_anio: {f:,} filas x {c} columnas · {(time.time() - t0) / 60:.1f} min")
    con.close()


if __name__ == "__main__":
    main()
